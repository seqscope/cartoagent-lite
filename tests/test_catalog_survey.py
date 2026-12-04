#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the catalog survey). Transform: author. Standard library
#   only; offline (made-up index rows and gene count files).
"""catalog_survey: the settings file data/catalog_survey.yaml is read and hold every rule; each exclusion rule gives its decision and
its reason; technologies, stages, tissues and organism groups; which sets qualify and how they are ranked; the gene
count files are read once, with one line per failure; a user's settings file changes a rule; a Dataset whose stage
is not stated is marked and goes with the adult ones, a postnatal day is not adult; likely duplicate deposits are
marked and kept; sections of one part of an organ are counted apart; the Datasets of the ranked sets come first;
the figure rule (technologies with a normal section of the whole organ, counted per technology; the same_region
values that pass; one day for embryonic and fetal sets, the day it counts and only that day's technologies and
Datasets) with its options, its columns (which Datasets count, per Dataset and per set) and its few lines in
SURVEY.md and in the printed summary; a day written two ways is one day, a name with two days has none; a stage or
same-region value no set can have, and part of ranking or figure_rule in a user's file, stop the run; a set that
meets the figure rule under the listing minimum keeps its Datasets in SURVEY.md; the script writes its four files; the rules page of the skill states every setting with
its value in the settings file; and no text says "shipped".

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
    """The settings file is read by lite's own reader, holds every key, and PyYAML reads the same values."""
    st = settings()
    assert sorted(st) == sorted(S.TOP_KEYS), sorted(st)
    assert st["minimum_technologies"] == 2 and st["ranking"]["whole_transcriptome_min_genes"] == 10000
    assert st["ranking"]["order"] == list(S.CRITERIA[:5]) and "technologies_whole_organ" in S.CRITERIA
    assert st["stages"][-1] == {"stage": "not stated"} and st["stage_not_stated_grouped_with"] == "adult"
    assert st["likely_duplicates"]["same"] == ["platform", "organism", "tissue", "n_rna_genes", "n_molecules"]
    assert st["exclude"]["protein"]["channel_prefix"] == "p-" and st["mixed_organism_mark"] == "+"
    assert st["technology"]["chemistry"][0]["label"] == "3'"
    assert st["tissue_merge"]["olfactory bulb"] == "brain" and st["same_region"][0]["value"] == "same"
    F = st["figure_rule"]
    assert (F["minimum_technologies"], F["same_region"], F["one_day_stages"]) == (3, ["same"], ["embryonic", "fetal"])
    assert sorted(F) == sorted(S.FIGURE_KEYS + S.FIGURE_OPTIONAL) and F["whole_organ_only"] is False
    assert miniyaml.load(miniyaml.dump(st)) == st, "the settings a run writes can be given back with --settings"
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml is not None:
        with open(S.DEFAULT_SETTINGS, encoding="utf-8") as fh:
            assert yaml.safe_load(fh) == st, "PyYAML and miniyaml read the settings file differently"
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
    # figure_rule is replaced whole, so a user's figure_rule names all its keys; a wrong one is one sentence
    with open(mine, "w") as fh:
        fh.write("figure_rule:\n  minimum_technologies: 4\n")
    assert "figure_rule must hold the keys" in raises(lambda: S.load_settings(mine))
    for wrong, said in (({"minimum_technologies": 0}, "whole number"), ({"same_region": []}, "at least one value"),
                        ({"one_day": []}, "one_day")):
        F2 = dict(F, **wrong)
        assert said in raises(lambda: S.check_settings(dict(st, figure_rule=F2))), wrong
    # a settings file of an older run, with no figure_rule, takes it from data/catalog_survey.yaml
    with open(mine, "w") as fh:
        fh.write("minimum_technologies: 2\n")
    assert S.load_settings(mine)["figure_rule"] == F
    # a figure_rule of an older run, with no whole_organ_only, still loads and takes the default (false); the
    # sources say which keys came from the user's file and which are defaults
    with open(mine, "w") as fh:
        fh.write(miniyaml.dump({"figure_rule": {k: F[k] for k in S.FIGURE_KEYS}}))
    sources = {}
    old = S.load_settings(mine, sources=sources)
    assert old["figure_rule"]["whole_organ_only"] is False, old["figure_rule"]
    not_stated = f"{S.DEFAULT_FROM}; settings file {mine} does not state it"
    assert sources == {"figure_rule.whole_organ_only": not_stated}, "values equal to the defaults are defaults"
    assert S._from(sources, "figure_rule.minimum_technologies") == S.DEFAULT_FROM == S._from(sources, "exclude.cancer")
    assert S._from(sources, "figure_rule.whole_organ_only").startswith(S.DEFAULT_FROM)
    # the run is told once that part sections now count with such a file; not when the file states the key
    notes = []
    S.load_settings(mine, notes=notes)
    assert len(notes) == 1 and "whole_organ_only: true" in notes[0] and "--figure-whole-organ-only" in notes[0], notes
    with open(mine, "w") as fh:
        fh.write(miniyaml.dump({"figure_rule": dict({k: F[k] for k in S.FIGURE_KEYS}, whole_organ_only=True)}))
    sources, notes = {}, []
    assert S.load_settings(mine, sources=sources, notes=notes)["figure_rule"]["whole_organ_only"] is True
    assert sources == {"figure_rule.whole_organ_only": f"settings file {mine}"} and not notes, (sources, notes)
    check_sources_per_value(st, mine)
    assert "true or false" in raises(lambda: S.check_settings(dict(st, figure_rule=dict(F, whole_organ_only="yes"))))


def check_sources_per_value(st, mine):
    """Where a value came from is decided per value, not per top-level key of the user's file: a value the file
    gives unchanged is a default (a copy of the whole file; the other parts of figure_rule and ranking, which
    must be given whole)."""
    user = f"settings file {mine}"
    rule_keys = ("exclude.cancer", "exclude.cancer.id_last_part_words", "exclude.protein", "organism_groups",
                 "tissue_merge", "stage_not_stated_grouped_with", "technology.unstated_preparation_counts",
                 "likely_duplicates.same", "minimum_technologies", "ranking.normal_disease",
                 "figure_rule.whole_organ_only", "figure_rule.one_day_stages", "figure_rule.minimum_technologies",
                 "figure_rule.same_region")

    def marked(data):
        with open(mine, "w") as fh:
            fh.write(miniyaml.dump(data))
        sources = {}
        S.load_settings(mine, sources=sources)
        return sorted(k for k in rule_keys if S._from(sources, k) != S.DEFAULT_FROM), sources
    # a copy of the whole settings file, as a run writes it: every rule is still a default
    assert marked(st) == ([], {}), marked(st)
    # the whole file with one value changed: that rule alone is the user's
    assert marked(dict(st, minimum_technologies=3))[0] == ["minimum_technologies"]
    # figure_rule given whole with one part changed: only that part
    got, sources = marked({"figure_rule": dict(st["figure_rule"], minimum_technologies=4)})
    assert got == ["figure_rule.minimum_technologies"] and sources == {"figure_rule.minimum_technologies": user}, got
    # ranking given whole with a part that has no line of its own changed: "normal only" stays a default
    got, sources = marked({"ranking": dict(st["ranking"], whole_transcriptome_min_genes=15000)})
    assert got == [] and sources == {"ranking.whole_transcriptome_min_genes": user}, (got, sources)
    assert marked({"ranking": dict(st["ranking"], normal_disease=["normal", "reactive"])})[0] == \
        ["ranking.normal_disease"]
    # a table changed in one line, or with a line taken out, is the user's; so is a list of rules
    T = dict(st["tissue_merge"])
    T.pop("hippocampus")
    assert marked({"tissue_merge": T})[0] == ["tissue_merge"]
    assert marked({"tissue_merge": dict(st["tissue_merge"], spinal_cord="brain")})[0] == ["tissue_merge"]
    assert marked({"organism_groups": st["organism_groups"][:1]})[0] == ["organism_groups"]
    # a rule that reads some parts of its key is not marked for a change to another part
    C = st["exclude"]["cancer"]
    ex = dict(st["exclude"], cancer=dict(C, id_last_part_words=["crc"]))
    assert marked({"exclude": ex})[0] == ["exclude.cancer.id_last_part_words"]
    ex = dict(st["exclude"], cancer=dict(C, words=C["words"] + ["polyp"]))
    assert marked({"exclude": ex})[0] == ["exclude.cancer"]
    ex = dict(st["exclude"], protein=dict(st["exclude"]["protein"], platforms=[]))
    assert marked({"exclude": ex})[0] == ["exclude.protein"]
    # an option and a settings file on parts of one table: both are named
    assert S._from({"tissue_merge.a": "option --x", "tissue_merge.b": user}, "tissue_merge") == f"option --x; {user}"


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
    text = S.survey_markdown(rows, sets, st, "a made-up index", "the settings file", today="2026-01-01")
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
    assert "a section of one part of the brain (olfactory bulb): it can be a panel of a figure whose regions it " \
        "holds" in R["pix-ob-i"]["reason"], R["pix-ob-i"]["reason"]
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
    # (the part of the organ shows in counts_for_figure: "no: a section of one part of the organ (...)")
    for col in ("meets_figure_rule", "figure_rule_failed", "n_figure_technologies", "figure_day", "same_region",
                "figure_technologies"):
        assert S.SET_COLUMNS.index(col) < 12, col
    for col in ("stage", "set_stage", "likely_duplicates", "decision", "counts_for_figure", "disease"):
        assert S.SURVEY_COLUMNS.index(col) < 12, col
    # a section of one part counts for the figure rule, and names the part (the organ_part column stays)
    assert R["pix-ob-i"]["counts_for_figure"] == \
        "yes: a section of one part of the organ (olfactory bulb); stage not stated, taken as adult", R["pix-ob-i"]
    assert "one part only: olfactory bulb" in text
    # ... and not with figure_rule.whole_organ_only (option --figure-whole-organ-only), as before 2026-12-04
    st_w = dict(st, figure_rule=dict(st["figure_rule"], whole_organ_only=True))
    Rw = by_id(S.survey(DUP_ROWS, {}, st_w)[0])
    assert Rw["pix-ob-i"]["counts_for_figure"] == \
        "no: a section of one part of the organ (olfactory bulb; figure_rule.whole_organ_only)", Rw["pix-ob-i"]
    assert "not counted for a figure, which counts only sections of the whole brain" in Rw["pix-ob-i"]["reason"]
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


HUMAN = "Human (Homo sapiens)"
FIG_ROWS = [
    # human kidney (judged 'same'): three technologies with a normal section of the whole organ, and a fourth with a
    # diseased one only
    row("xen-kid-a", "Xenium-V1", "kidney", organism=HUMAN, name="Human kidney FFPE"),
    row("vhd-kid-b", "VisiumHD", "kidney", organism=HUMAN),
    row("cos-kid-c", "CosMx-SMI", "kidney", organism=HUMAN, genes=960),
    row("g4x-kid-d", "Singular-G4X", "kidney", organism=HUMAN, disease="chronic kidney disease"),
    # mouse brain (judged 'same'): three technologies with a section of the whole organ and three with a normal
    # sample, but only two with a normal section of the whole organ
    row("mer-brain-a", "MERFISH", "brain"),
    row("cos-brain-b", "CosMx-SMI", "brain", genes=960),
    row("xen-brain-c", "Xenium-V1", "hippocampus"),
    row("vhd-brain-d", "VisiumHD", "brain", disease="Alzheimer's disease"),
    # human spleen: three technologies, nobody judged the region
    row("xen-spl-a", "Xenium-V1", "spleen", organism=HUMAN),
    row("vhd-spl-b", "VisiumHD", "spleen", organism=HUMAN),
    row("cos-spl-c", "CosMx-SMI", "spleen", organism=HUMAN, genes=960),
]


def check_figure_rule():
    """A set meets the figure rule with enough technologies that each have a normal section of the whole organ
    (counted per technology, not as two separate counts), and a same_region value of the list; the columns say
    which part fails in plain words; SURVEY.md and the printed summary give the few lines."""
    st = settings()
    rows, sets = S.survey(FIG_ROWS, {}, st)
    key = {(s["tissue"], s["organism_group"]): s for s in sets}
    kid, brain, spl = key[("kidney", "human_primate")], key[("brain", "mouse_rodent")], key[("spleen", "human_primate")]
    assert all(set(s) == set(S.SET_COLUMNS) for s in sets)
    assert (kid["n_technologies"], kid["n_technologies_normal_whole_organ"], kid["meets_figure_rule"],
            kid["figure_rule_failed"]) == (4, 3, "yes", ""), kid
    assert kid["technologies_normal_whole_organ"] == "CosMx-SMI 1k; VisiumHD probe; Xenium-V1 FFPE", kid
    # a section of one part (a hippocampus) counts: three technologies with a normal sample
    assert (brain["n_figure_technologies"], brain["meets_figure_rule"]) == (3, "yes"), brain
    assert brain["figure_technologies"] == "CosMx-SMI 1k; MERFISH; Xenium-V1", brain
    assert brain["figure_technologies_part_only"] == "Xenium-V1" and kid["figure_technologies_part_only"] == ""
    assert brain["figure_datasets"] == "cos-brain-b; mer-brain-a; xen-brain-c", brain
    # with whole_organ_only, as before: the two older counts are both 3, yet no three technologies meet both
    stw = dict(st, figure_rule=dict(st["figure_rule"], whole_organ_only=True))
    brain_w = next(s for s in S.survey(FIG_ROWS, {}, stw)[1] if s["tissue"] == "brain")
    assert (brain["n_technologies_whole_organ"], brain["n_technologies_normal"]) == (3, 3), brain
    assert (brain_w["n_technologies_normal_whole_organ"], brain_w["meets_figure_rule"]) == (2, "no"), brain_w
    assert brain_w["figure_rule_failed"] == \
        "only 2 technologies with a normal sample that is a section of the whole organ (3 needed)", brain_w
    assert brain["qualifies"] == "yes" and brain["days"] == "", "the survey's own listing does not change"
    assert spl["figure_rule_failed"] == "same region is 'not judged' (needed: same)", spl
    # the settings decide: the minimum, and the same_region values that pass
    st2 = dict(st, figure_rule=dict(st["figure_rule"], minimum_technologies=2, same_region=["same", "not judged"]))
    key2 = {(s["tissue"], s["organism_group"]): s for s in S.survey(FIG_ROWS, {}, st2)[1]}
    assert all(key2[k]["meets_figure_rule"] == "yes" for k in key2 if key2[k]["n_datasets"] > 1), key2
    st3 = dict(st, figure_rule=dict(st["figure_rule"], minimum_technologies=4))
    kid3 = next(s for s in S.survey(FIG_ROWS, {}, st3)[1] if s["tissue"] == "kidney")
    assert kid3["figure_rule_failed"] == "only 3 technologies with a normal sample (4 needed)", kid3
    # the count can rank the sets
    S.check_settings(dict(st, ranking=dict(st["ranking"], order=["technologies_normal_whole_organ"])))
    # a few lines: how many sets have two or more technologies, which meet the rule, why the others do not
    lines = S.in_short(sets, st)
    assert lines[0] == "3 of 3 sets have 2 or more technologies (setting minimum_technologies).", lines
    assert lines[2].startswith("2 sets meet the figure rule (setting figure_rule: at least 3 technologies with a "
                               "normal sample (disease: normal) that is a section of the whole organ or of one part "
                               "of it; same region: same; embryonic and fetal sets: Datasets of one day):"), lines[2]
    assert lines[3] == "- brain, adult, mouse_rodent: 3 technologies with a normal sample (CosMx-SMI 1k; MERFISH; " \
                       "Xenium-V1); from a section of one part of the organ only: Xenium-V1", lines[3]
    assert lines[4] == "- kidney, adult, human_primate: 3 technologies with a normal sample " \
                       "(CosMx-SMI 1k; VisiumHD probe; Xenium-V1 FFPE)", lines[4]
    assert lines[6].startswith("The panels of a figure start from the Datasets that count for the figure rule"), lines
    assert lines[8] == "1 set with 2 or more technologies does not meet it:", lines
    assert lines[9] == "- spleen, adult, human_primate: same region is 'not judged' (needed: same)", lines
    lines_w = S.in_short(S.survey(FIG_ROWS, {}, stw)[1], stw)
    assert "that is a section of the whole organ; same region" in lines_w[2], lines_w
    assert "- brain, adult, mouse_rodent: only 2 technologies with a normal sample that is a section of the whole " \
           "organ (3 needed)" in lines_w, lines_w
    text = S.survey_markdown(rows, sets, st, "x", "the settings file data/catalog_survey.yaml", today="2026-01-01")
    assert "## In short" in text and text.index("## In short") < text.index("## Included and excluded")
    for line in lines:
        assert line in text, line
    assert "| 3 | meets it |" in text and "| 3 | no: same region is 'not judged'" in text, text
    # which Datasets count: the column of survey.tsv, the set's list, and the column of the set's table in SURVEY.md
    R = by_id(rows)
    assert R["xen-kid-a"]["counts_for_figure"] == "yes: stage not stated, taken as adult", R["xen-kid-a"]
    assert R["xen-brain-c"]["counts_for_figure"].startswith("yes: a section of one part of the organ (hippocampus)")
    assert R["g4x-kid-d"]["counts_for_figure"] == "no: not a normal sample (disease: chronic kidney disease)"
    assert kid["figure_datasets"] == "cos-kid-c; vhd-kid-b; xen-kid-a" and kid["n_figure_technologies"] == 3, kid
    assert "| Counts for the figure rule |" in text
    assert "| no: not a normal sample (disease: chronic kidney disease) |" in text
    assert "Figure rule: meets it, with CosMx-SMI 1k; VisiumHD probe; Xenium-V1 FFPE." in text
    assert all(r["counts_for_figure"] == "no: excluded" for r in rows if r["decision"] == "excluded")
    # --normal-disease (setting ranking.normal_disease) decides which diseases count as normal
    st5 = dict(st, ranking=dict(st["ranking"], normal_disease=["normal", "alzheimer's disease"]))
    brain5 = next(s for s in S.survey(FIG_ROWS, {}, st5)[1] if s["tissue"] == "brain")
    assert (brain5["n_figure_technologies"], brain5["meets_figure_rule"]) == (4, "yes"), brain5
    st5w = dict(st5, figure_rule=dict(st5["figure_rule"], whole_organ_only=True))
    brain5w = next(s for s in S.survey(FIG_ROWS, {}, st5w)[1] if s["tissue"] == "brain")
    assert (brain5w["n_figure_technologies"], brain5w["meets_figure_rule"]) == (3, "yes"), brain5w
    assert "(disease: normal or alzheimer's disease)" in S.figure_rule_words(st5)


EMB_ROWS = [
    row("mer-emb-a", "MERFISH", "embryo", name="Mouse embryo E14.5"),
    row("ste-emb-b", "Stereo-seq", "whole embryo", name="Whole embryo E14.5 fresh frozen"),
    row("vhd-emb-c", "VisiumHD", "whole embryo", name="Visium HD mouse embryo (B6, E14.5)"),
    row("xen-emb-d", "Xenium-V1", "whole embryo", name="Mouse embryo E16 FFPE"),
    row("cos-emb-e", "CosMx-SMI", "whole embryo", name="Mouse embryo section", genes=960),
    row("mer-fetal-f", "MERFISH", "brain", organism=HUMAN, name="GW20 fetal cortex"),
]


def check_figure_days():
    """An embryonic or fetal Dataset has its day; a set says whether its Datasets are of one day or several; the
    figure rule counts technologies on one day, and a Dataset with no day is not counted."""
    st = settings()
    rows, sets = S.survey(EMB_ROWS, {}, st)
    R = by_id(rows)
    assert [R[i]["day"] for i in ("mer-emb-a", "ste-emb-b", "vhd-emb-c", "xen-emb-d", "cos-emb-e")] == \
        ["E14.5", "E14.5", "E14.5", "E16", ""]
    assert R["mer-fetal-f"]["day"] == "GW20" and "day GW20" in R["mer-fetal-f"]["reason"]
    assert S.day_of("Adult mouse brain E14 panel", "", "adult", st) == "", "only the stages of one_day_stages"
    emb = next(s for s in sets if s["tissue"] == "whole embryo")
    assert emb["days"] == "several days: E14.5, E16; no one day stated for 1 Dataset", emb["days"]
    # all days together: 5 technologies; the figure rule counts the day with the most, E14.5: 3
    assert emb["n_technologies_normal_whole_organ"] == 5
    assert (emb["figure_day"], emb["n_figure_technologies"]) == ("E14.5", 3), emb
    assert emb["figure_technologies"] == "MERFISH; Stereo-seq FF; VisiumHD probe", emb
    assert emb["figure_datasets"] == "mer-emb-a; ste-emb-b; vhd-emb-c", emb
    assert R["xen-emb-d"]["counts_for_figure"] == "no: day E16; the figure rule counts day E14.5"
    assert R["cos-emb-e"]["counts_for_figure"] == "no: no one day stated"
    # judged 'partly' in the settings: fails on that, but three technologies share E14.5
    assert emb["figure_rule_failed"] == "same region is 'partly' (needed: same)", emb
    st2 = dict(st, figure_rule=dict(st["figure_rule"], same_region=["same", "partly"]))
    rows2, sets2 = S.survey(EMB_ROWS, {}, st2)
    emb2 = next(s for s in sets2 if s["tissue"] == "whole embryo")
    assert emb2["meets_figure_rule"] == "yes"
    # the line of a passing set names the day and the technologies of that day only, never those of all days
    line = next(x for x in S.in_short(sets2, st2) if x.startswith("- whole embryo"))
    assert line == ("- whole embryo, embryonic, mouse_rodent: 3 technologies with a normal sample "
                    "on day E14.5 (MERFISH; Stereo-seq FF; VisiumHD probe); only the Datasets of E14.5 count "
                    "(several days: E14.5, E16; no one day stated for 1 Dataset)"), line
    assert "Xenium" not in line and "CosMx" not in line
    # a second day that reaches the minimum is named, and the rule counts the day with the most
    more = EMB_ROWS + [row("mer-emb-g", "MERFISH", "embryo", name="Mouse embryo E16"),
                       row("ste-emb-h", "Stereo-seq", "whole embryo", name="Whole embryo E16 fresh frozen")]
    emb_m = next(s for s in S.survey(more, {}, st2)[1] if s["tissue"] == "whole embryo")
    assert emb_m["figure_day"] == "E14.5" and "E16 also has 3 or more technologies" in emb_m["days"], emb_m
    # without E14.5 on Stereo-seq, no day has three technologies
    rows3 = [r for r in EMB_ROWS if r["id"] != "ste-emb-b"]
    emb3 = next(s for s in S.survey(rows3, {}, st2)[1] if s["tissue"] == "whole embryo")
    assert emb3["figure_rule_failed"] == (
        "at most 2 technologies with a normal sample on any one day (3 needed; sections of "
        "different days are not compared; technologies per day: E14.5: 2, E16: 1; a Dataset with no one day stated "
        "is not counted)"), emb3["figure_rule_failed"]
    # no day reaches the minimum: no day is chosen, and no Dataset counts (a tie would pick one by chance)
    assert (emb3["figure_day"], emb3["n_figure_technologies"], emb3["figure_datasets"]) == ("", 2, ""), emb3
    R3 = by_id(S.survey(rows3, {}, st2)[0])
    assert R3["mer-emb-a"]["counts_for_figure"] == \
        "no: day E14.5; no one day has 3 technologies with a normal sample", R3["mer-emb-a"]
    # with no one-day stage, all days count together
    st4 = dict(st2, figure_rule=dict(st2["figure_rule"], one_day_stages=[]))
    emb4 = next(s for s in S.survey(rows3, {}, st4)[1] if s["tissue"] == "whole embryo")
    assert (emb4["meets_figure_rule"], emb4["days"]) == ("yes", ""), emb4
    fetal = next(s for s in sets if s["stage"] == "fetal")
    assert fetal["days"] == "one day: GW20", fetal


def check_no_shipped():
    """No text a reader sees says that rules hidden in the package apply: no "shipped" in the help, the settings
    file, the skill pages or SURVEY.md."""
    help_text = S._parser().format_help()
    with open(S.DEFAULT_SETTINGS, encoding="utf-8") as fh:
        yaml_text = fh.read()
    pages = ""
    for name in ("SKILL.md", os.path.join("reference", "lite.md"), os.path.join("reference", "rules.md")):
        with open(os.path.join(REPO_ROOT, "skills", "catalog-survey", name), encoding="utf-8") as fh:
            pages += fh.read()
    rows, sets = S.survey(FIG_ROWS, {}, settings())
    text = S.survey_markdown(rows, sets, settings(), "x", "the settings file data/catalog_survey.yaml")
    for where, t in (("--help", help_text), ("data/catalog_survey.yaml", yaml_text), ("the skill", pages),
                     ("SURVEY.md", text), ("the script", S.__doc__)):
        assert "shipped" not in t.lower(), where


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
    assert sorted(os.listdir(out)) == ["SURVEY.md", "rules_applied.tsv", "survey.tsv", "survey_sets.tsv",
                                       "survey_settings.yaml"]
    with open(os.path.join(out, "rules_applied.tsv")) as fh:
        got = [x.split("\t") for x in fh.read().splitlines()]
    assert got[0] == list(S.RULE_COLUMNS) and 10 <= len(got) - 1 <= 15, got
    assert next(x for x in got if x[-1] == "minimum_technologies")[2] == "option --min-technologies", got
    assert next(x for x in got if x[-1] == "exclude.cancer")[2] == S.DEFAULT_FROM, got
    # the settings a run wrote, given back unchanged: every rule keeps the source it had in that run but the
    # option, whose value is now the file's
    out_back = os.path.join(TMP, "out-back")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        assert S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", out_back, "--work",
                       os.path.join(TMP, "w2"), "--settings", os.path.join(out, "survey_settings.yaml")]) == 0
    with open(os.path.join(out_back, "rules_applied.tsv")) as fh:
        back = [x.split("\t") for x in fh.read().splitlines()[1:]]
    assert [x[-1] for x in back if x[2] != S.DEFAULT_FROM] == ["minimum_technologies"], back
    assert [x[:2] + x[3:] for x in back] == [x[:2] + x[3:] for x in got[1:]], "the same rules and numbers"
    with open(os.path.join(out, "survey.tsv")) as fh:
        lines = fh.read().splitlines()
    assert lines[0].split("\t") == list(S.SURVEY_COLUMNS) and len(lines) == 8, len(lines)
    used = miniyaml.loads_file(os.path.join(out, "survey_settings.yaml"))
    assert used["minimum_technologies"] == 1 and used["exclude"] == settings()["exclude"]
    # the settings a run wrote can be given back, also to name a technology as that run did
    assert S.load_settings(os.path.join(out, "survey_settings.yaml"))["minimum_technologies"] == 1
    assert S.technology_name("CosMx-SMI", "Mouse brain FFPE", "c", 960,
                             os.path.join(out, "survey_settings.yaml")) == "CosMx-SMI 1k FFPE"
    with open(os.path.join(out, "SURVEY.md")) as fh:
        text = fh.read()
    assert "--min-technologies 1" in text and "the settings file data/catalog_survey.yaml" in text
    assert "Datasets included" in buf.getvalue() and "meet the figure rule" in buf.getvalue()
    # the options of the figure rule are written into the settings used and named in SURVEY.md
    out2 = os.path.join(TMP, "out2")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        code = S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", out2, "--work", os.path.join(TMP, "w2"),
                       "--figure-min-technologies", "2", "--figure-same-region", "same", "not judged",
                       "--figure-one-day-stages"])
    assert code == 0, err.getvalue()
    F = miniyaml.loads_file(os.path.join(out2, "survey_settings.yaml"))["figure_rule"]
    assert (F["minimum_technologies"], F["same_region"], F["one_day_stages"]) == (2, ["same", "not judged"], [])
    with open(os.path.join(out2, "SURVEY.md")) as fh:
        text = fh.read()
    assert "--figure-min-technologies 2, --figure-same-region same not judged, --figure-one-day-stages" in text
    assert "same region: same or not judged)" in text, text
    assert "| Same region in the sections of a set (a person's judgement) (`figure_rule.same_region`) | same, not " \
           "judged | option --figure-same-region |" in text, text
    # --figure-whole-organ-only gives the earlier figure rule, and the rules applied say so
    out3 = os.path.join(TMP, "out3")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        code = S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", out3, "--work", os.path.join(TMP, "w2"),
                       "--figure-whole-organ-only"])
    assert code == 0, err.getvalue()
    assert miniyaml.loads_file(os.path.join(out3, "survey_settings.yaml"))["figure_rule"]["whole_organ_only"] is True
    with open(os.path.join(out3, "SURVEY.md")) as fh:
        text = fh.read()
    assert "| only whole organs count | option --figure-whole-organ-only |" in text, text
    # a figure_rule without whole_organ_only (a settings file of an older run): read, and the run says in one
    # line that part sections now count; with the option the line is not printed
    older = os.path.join(TMP, "older.yaml")
    with open(older, "w") as fh:
        fh.write(miniyaml.dump({"figure_rule": {k: settings()["figure_rule"][k] for k in S.FIGURE_KEYS}}))
    for more, said in (([], 1), (["--figure-whole-organ-only"], 0)):
        buf4 = io.StringIO()
        with contextlib.redirect_stdout(buf4), contextlib.redirect_stderr(err):
            assert S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", os.path.join(TMP, "out4"), "--work",
                           os.path.join(TMP, "w2"), "--settings", older] + more) == 0, err.getvalue()
        assert buf4.getvalue().count("does not state whole_organ_only") == said, buf4.getvalue()
    with open(os.path.join(TMP, "out4", "rules_applied.tsv")) as fh:
        assert "\toption --figure-whole-organ-only\t" in fh.read()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = S.main(["--index", os.path.join(TMP, "no-index"), "--no-gene-counts", "--out-dir", out])
    assert code == 2 and err.getvalue().startswith("error: ") and err.getvalue().count("\n") == 1, err.getvalue()


def check_rules_page():
    """The rules page of the skill names every setting, its option, and its value in the settings file."""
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
              + st["figure_rule"]["same_region"] + st["figure_rule"]["one_day_stages"]
              + ["--min-technologies", "--figure-min-technologies", "--figure-same-region",
                 "--figure-one-day-stages", "--normal-disease", "--wt-min-genes", "--settings",
                 "--figure-whole-organ-only", "rules_applied.tsv"]
              + [str(st["minimum_technologies"]), str(R["whole_transcriptome_min_genes"]), st["gene_counts_file"],
                 "15000", f"{len(st['same_region'])} sets judged"])
    for word in listed:
        assert str(word) in page, f"rules.md does not state the value {word!r}"
    for sub in ("exclude.cancer.not_the_sample", "exclude.cancer.id_last_part_words", "exclude.protein.platforms",
                "exclude.protein.channel_prefix", "technology.chemistry", "technology.preparation",
                "technology.unstated_preparation_counts", "ranking.order", "ranking.whole_transcriptome_min_genes",
                "likely_duplicates.same", "part_of_organ", "figure_rule.minimum_technologies",
                "figure_rule.same_region", "figure_rule.one_day_stages", "figure_rule.day_patterns",
                "figure_rule.whole_organ_only",
                "ranking.same_region_points", "ranking.normal_disease"):
        assert f"`{sub}`" in page, sub
        node = st
        for part in sub.split("."):
            node = node[part]


def check_day_reading():
    """The day is the unit and the number: one age written two ways is one day, a fraction after a point or a
    hyphen is read, ".0" is dropped, a Stereo-seq chip position (E1S1) is not a day, and a name with two different
    days has none (with a reason). A settings file of an older run, with plain patterns, still reads days."""
    st = settings()
    cases = [("Human fetal brain 12 pcw", "a", "PCW12"), ("Human fetal brain PCW 12", "b", "PCW12"),
             ("Human fetal brain PCW12", "c", "PCW12"), ("fetal brain GW 20", "d", "GW20"),
             ("fetal brain gestational week 20", "e", "GW20"), ("Mouse embryo", "stereo-e16-5-x", "E16.5"),
             ("Mouse embryonic day 14", "g", "E14"), ("Mouse embryo E9.5_E1S1", "h", "E9.5"),
             ("Mouse embryo E14.0", "i", "E14"), ("StereoSeq E16 Whole Embryo E1S3", "stereoseq-e16-e1s3", "E16"),
             ("Mouse embryo E12-50um", "j", "E12"), ("Mouse embryo E12 and E14 multi-sample", "k", ""),
             ("Mouse embryo (E2 slide) E13", "l", ""), ("Embryo TS23", "m", ""),
             ("Mouse embryo E14.5", "mouse-e14-5", "E14.5")]
    for name, did, day in cases:
        stage = "fetal" if "fetal" in name else "embryonic"
        assert S.day_of(name, did, stage, st) == day, (name, did, S.days_in(name, did, stage, st))
    r = S.classify(row("k", "MERFISH", "embryo", name="Mouse embryo E12 and E14 multi-sample"), None, st)
    assert r["day"] == "" and "the name or id states several days (E12, E14): no one day" in r["reason"], r
    # three technologies of one week written two ways meet the rule on that week
    rows = [row("a1", "MERFISH", "brain", organism=HUMAN, name="Human fetal brain 12 pcw"),
            row("b1", "Xenium-V1", "brain", organism=HUMAN, name="Human fetal brain PCW 12 FFPE"),
            row("c1", "VisiumHD", "brain", organism=HUMAN, name="Human fetal brain PCW12")]
    st2 = dict(st, figure_rule=dict(st["figure_rule"], same_region=["same", "not judged"]))
    fetal = S.survey(rows, {}, st2)[1][0]
    assert (fetal["days"], fetal["meets_figure_rule"], fetal["figure_day"]) == ("one day: PCW12", "yes", "PCW12"), fetal
    # plain patterns, as in a settings file of an older run, give the text found
    old = dict(st, figure_rule=dict(st["figure_rule"], day_patterns=["\\be\\d{1,2}(\\.\\d)?\\b", "\\bgw ?\\d+\\b"]))
    S.check_settings(old)
    assert S.day_of("Mouse embryo E14.5", "", "embryonic", old) == "E14.5"
    assert S.day_of("fetal GW 20", "", "fetal", old) == "GW20"
    # a line with a unit needs a group for the number; a line has the keys unit and pattern
    F = st["figure_rule"]
    nogroup = dict(st, figure_rule=dict(F, day_patterns=[{"unit": "E", "pattern": "e\\d+"}]))
    assert "has no group for the number" in raises(lambda: S.check_settings(nogroup))
    badkey = dict(st, figure_rule=dict(F, day_patterns=[{"unit": "E", "regex": "e(\\d+)"}]))
    assert "holds the keys unit and pattern" in raises(lambda: S.check_settings(badkey))
    notre = dict(st, figure_rule=dict(F, day_patterns=[{"unit": "E", "pattern": "e(\\d+"}]))
    assert "not a regular expression" in raises(lambda: S.check_settings(notre))


def check_rule_values():
    """A word that no set can have stops the run with one sentence: a one-day stage that is not a stage, a
    same_region value that is not a value (case counts); a settings file that gives part of ranking says that the
    whole key must be given. A set that meets the figure rule under the listing minimum still has its Datasets in
    SURVEY.md."""
    st = settings()
    F = st["figure_rule"]
    said = raises(lambda: S.check_settings(dict(st, figure_rule=dict(F, one_day_stages=["embryo"]))))
    assert "figure_rule.one_day_stages names 'embryo', which is not a stage of the settings" in said, said
    said = raises(lambda: S.check_settings(dict(st, figure_rule=dict(F, same_region=["Same"]))))
    assert "figure_rule.same_region holds 'Same', which no set can have; the values are same, partly" in said, said
    S.check_settings(dict(st, figure_rule=dict(F, same_region=["same", "partly", "not judged"])))
    mine = os.path.join(TMP, "ranking.yaml")
    with open(mine, "w") as fh:
        fh.write("ranking:\n  normal_disease: [normal, reactive]\n")
    said = raises(lambda: S.load_settings(mine))
    assert said.startswith("ranking must hold the keys order, whole_transcriptome_min_genes, same_region_points, "
                           "normal_disease, and ranking of the settings file ") and "copy all of ranking" in said, said
    assert "lacks order, whole_transcriptome_min_genes, same_region_points:" in said, said
    with open(mine, "w") as fh:
        fh.write("figure_rule:\n  minimum_technologies: 4\n")
    assert "copy all of figure_rule" in raises(lambda: S.load_settings(mine))
    # the options: a wrong word stops the run (exit 2, one line)
    for opts, words in ((["--figure-one-day-stages", "embryo"], "'embryo'"), (["--figure-same-region", "Same"], "'Same'")):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", os.path.join(TMP, "bad"), "--work",
                           os.path.join(TMP, "w3")] + opts)
        assert code == 2 and words in err.getvalue() and err.getvalue().count("\n") == 1, err.getvalue()
    # --min-technologies above the figure minimum: a set that meets the figure rule is named and its Datasets are
    # in SURVEY.md, under "Not ranked"
    st5 = dict(st, minimum_technologies=5)
    rows, sets = S.survey(FIG_ROWS, {}, st5)
    kid = next(s for s in sets if s["tissue"] == "kidney")
    assert (kid["qualifies"], kid["rank"], kid["meets_figure_rule"]) == ("no", "", "yes"), kid
    lines = S.in_short(sets, st5)
    assert any(x.startswith("- kidney, adult, human_primate:") and "not ranked (fewer than 5 technologies in all)"
               in x for x in lines), lines
    text = S.survey_markdown(rows, sets, st5, "x", "y", today="2026-01-01")
    assert "### Not ranked: kidney, adult, human_primate" in text and "`s3://toy-bucket/data/xen-kid-a/catalog.yaml`" \
        in text, text


def check_stage_not_stated_counts():
    """A Dataset whose name states no stage is taken as adult: it is in the adult set, counts for its figure rule,
    its reason says "stage not stated" and its counts_for_figure marks it; a stated adult needs no mark. With
    stage_not_stated_grouped_with empty it forms a set of its own and counts there, with no mark."""
    st = settings()
    rows = [row("mer-kid-a", "MERFISH", "kidney", name="Mouse kidney"),
            row("xen-kid-b", "Xenium-V1", "kidney", name="Adult mouse kidney FFPE"),
            row("vhd-kid-c", "VisiumHD", "kidney", name="Mouse kidney 8wk")]
    got, sets = S.survey(rows, {}, st)
    R = by_id(got)
    a = R["mer-kid-a"]
    assert (a["stage"], a["set_stage"], a["stage_from"]) == ("not stated", "adult", ""), a
    assert "stage not stated" in a["reason"] and a["counts_for_figure"] == "yes: stage not stated, taken as adult", a
    assert R["xen-kid-b"]["counts_for_figure"] == "yes" and R["vhd-kid-c"]["counts_for_figure"] == "yes"
    kid = next(s for s in sets if s["tissue"] == "kidney")
    assert (kid["stage"], kid["meets_figure_rule"], kid["n_figure_technologies"]) == ("adult", "yes", 3), kid
    assert "mer-kid-a" in kid["figure_datasets"] and kid["n_stage_not_stated"] == 1
    own = dict(st, stage_not_stated_grouped_with="")
    R2 = by_id(S.survey(rows, {}, own)[0])
    assert (R2["mer-kid-a"]["set_stage"], R2["mer-kid-a"]["counts_for_figure"]) == ("not stated", "yes"), R2


def check_rules_applied():
    """rules_applied.tsv and the section of SURVEY.md: one line per rule, short enough to read, with its value,
    where the value came from (a default of data/catalog_survey.yaml, an option, or the user's settings file, per
    key) and how many Datasets it left out or did not count; the section comes before the long tables."""
    st = settings()
    counts = {k: S.gene_summary(v, "p-") for k, v in GENES.items()}
    rows, sets = S.survey(ROWS + FIG_ROWS + EMB_ROWS, counts, st)
    rules = S.rules_applied(rows, sets, st)
    assert 10 <= len(rules) <= 15 and all(list(r) == list(S.RULE_COLUMNS) for r in rules), rules
    by = {r["setting"]: r for r in rules}
    assert all(r["from"] == S.DEFAULT_FROM for r in rules), "no option, no settings file: every value a default"
    # each rule has its number in one of three columns, so that a Dataset a rule only marked is not read as left
    # out: left_out is the Datasets excluded from the survey, and nothing else
    kinds = {r["setting"]: [c for c in S.RULE_COUNTS if r[c]] for r in rules}
    assert all(len(v) <= 1 for v in kinds.values()), kinds
    assert sum(r["left_out"] for r in rules) == sum(1 for r in rows if r["decision"] == "excluded")
    assert {k for k, v in kinds.items() if v == ["left_out"]} == {
        "exclude.cancer", "exclude.cancer.id_last_part_words", "exclude.protein", "organism_groups"}, kinds
    for k in ("tissue_merge", "stage_not_stated_grouped_with", "technology.unstated_preparation_counts",
              "likely_duplicates.same", "minimum_technologies", "figure_rule.whole_organ_only"):
        assert by[k]["left_out"] == by[k]["no_figure"] == 0 and "none left out" in by[k]["effect"], by[k]
    for k in ("ranking.normal_disease", "figure_rule.one_day_stages", "figure_rule.minimum_technologies",
              "figure_rule.same_region"):
        assert by[k]["left_out"] == by[k]["marked_only"] == 0, by[k]
    by = {k: dict(r, datasets=sum(r[c] for c in S.RULE_COUNTS)) for k, r in by.items()}
    assert by["exclude.cancer"]["datasets"] == 2 and by["exclude.cancer"]["effect"] == "left out"
    assert by["exclude.cancer.id_last_part_words"]["datasets"] == 1
    assert by["exclude.protein"]["datasets"] == 3 and "1 kept for their RNA part" in by["exclude.protein"]["effect"]
    assert by["organism_groups"]["datasets"] == 2
    assert by["ranking.normal_disease"]["datasets"] == 3, by["ranking.normal_disease"]   # fibrosis, CKD, AD
    # two hippocampus sections count; the two fetal cortex sections of GW20 are part sections too, but no day of
    # their set has enough technologies, so they do not count and are not in the number
    part_rows = [r for r in rows if r["decision"] == "included" and r["organ_part"]]
    assert len(part_rows) == 4 and sum(1 for r in part_rows if r["counts_for_figure"].startswith("yes")) == 2
    assert by["figure_rule.whole_organ_only"]["marked_only"] == 2, by["figure_rule.whole_organ_only"]
    assert by["figure_rule.whole_organ_only"]["effect"] == (
        "counted for a figure, marked with the part; none left out (2 more normal part sections are not counted "
        "by another rule)"), by["figure_rule.whole_organ_only"]
    # two of E16 and one with no day, in the embryo set that counts E14.5; the fetal brain of GW20 has one
    # technology: it is not counted by the minimum, not by this rule
    assert by["figure_rule.one_day_stages"]["datasets"] == 3, by["figure_rule.one_day_stages"]
    # human heart (2), fetal brain of GW20 (2), mouse heart (1)
    assert by["figure_rule.minimum_technologies"]["datasets"] == 5, by["figure_rule.minimum_technologies"]
    assert by["figure_rule.minimum_technologies"]["effect"] == "in 3 sets with fewer technologies: no figure"
    assert by["stage_not_stated_grouped_with"]["value"] == "taken as adult"
    assert "same, partly" not in by["figure_rule.same_region"]["value"] and by["figure_rule.same_region"]["value"] == "same"
    # xen-liver-b beside Xenium FF and FFPE liver; xen-kidney-l beside the Xenium FFPE kidney
    assert by["technology.unstated_preparation_counts"]["datasets"] == 2, by["technology.unstated_preparation_counts"]
    for r in rules:
        assert len(r["rule"]) + len(str(r["value"])) < 200, r
    # with whole_organ_only the part sections are not counted, and the line says so
    stw = dict(st, figure_rule=dict(st["figure_rule"], whole_organ_only=True))
    byw = {r["setting"]: r for r in S.rules_applied(*S.survey(ROWS + FIG_ROWS, counts, stw), stw)}
    assert (byw["figure_rule.whole_organ_only"]["value"], byw["figure_rule.whole_organ_only"]["effect"]) == \
        ("only whole organs count", "not counted for a figure; kept in their sets")
    roww = S.survey(ROWS + FIG_ROWS, counts, stw)[0]
    assert byw["figure_rule.whole_organ_only"]["no_figure"] == sum(
        1 for r in roww if r["counts_for_figure"].startswith("no: a section of one part of the organ")) > 0
    assert byw["figure_rule.whole_organ_only"]["marked_only"] == 0
    # where a value came from, per key
    sources = {"figure_rule": "settings file mine.yaml", "figure_rule.whole_organ_only": S.DEFAULT_FROM,
               "ranking.normal_disease": "option --normal-disease"}
    by2 = {r["setting"]: r for r in S.rules_applied(rows, sets, st, sources)}
    assert by2["figure_rule.minimum_technologies"]["from"] == "settings file mine.yaml"
    assert by2["figure_rule.whole_organ_only"]["from"] == S.DEFAULT_FROM
    assert by2["ranking.normal_disease"]["from"] == "option --normal-disease"
    assert by2["exclude.cancer"]["from"] == S.DEFAULT_FROM
    text = S.survey_markdown(rows, sets, st, "x", "y", today="2026-01-01", sources=sources)
    assert text.index("## In short") < text.index("## Rules applied") < text.index("## Included and excluded")
    assert "| Rule | Value | From | Left out | Kept, no figure | Kept, only marked | What it did |" in text
    assert "| Only a normal sample counts for a figure (`ranking.normal_disease`) | normal | option --normal-disease " \
           "| 0 | 3 | 0 |" in text, text
    # a user's settings file and an option, through the script
    mine = os.path.join(TMP, "rules.yaml")
    with open(mine, "w") as fh:
        fh.write("tissue_merge:\n  hippocampus: brain\n")
    out = os.path.join(TMP, "out-rules")
    with contextlib.redirect_stdout(io.StringIO()):
        assert S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", out, "--work", os.path.join(TMP, "w4"),
                       "--settings", mine, "--figure-min-technologies", "2"]) == 0
    with open(os.path.join(out, "rules_applied.tsv")) as fh:
        got = {x.split("\t")[-1]: x.split("\t") for x in fh.read().splitlines()[1:]}
    assert got["tissue_merge"][1:3] == ["hippocampus -> brain", f"settings file {mine}"], got["tissue_merge"]
    assert got["figure_rule.minimum_technologies"][1:3] == ["2", "option --figure-min-technologies"]
    assert got["figure_rule.same_region"][2] == S.DEFAULT_FROM


def check_technology_name():
    """One plain function names a Dataset's technology as the survey does, from the default settings, the path of
    a user's settings file (its technology key replaces the default) or settings already read."""
    st = settings()
    assert S.technology_name("CosMx-SMI", "Mouse brain FFPE", "cos-brain", 960) == "CosMx-SMI 1k FFPE"
    assert S.technology_name("CosMx-SMI", "Mouse brain", "cos-brain", "18900") == "CosMx-SMI WTx"
    assert S.technology_name("VisiumHD", "Mouse brain", "vhd-3prime-brain", 19000, st) == "VisiumHD 3'"
    assert S.technology_name("Stereo-seq", "Mouse kidney V1.2 fresh frozen", "ste-kid") == "Stereo-seq FF"
    assert S.technology_name("", "", "x") == "", "no platform: nothing to name"
    mine = os.path.join(TMP, "tech.yaml")
    T = dict(st["technology"], chemistry=list(st["technology"]["chemistry"]) + [
        {"platform": "Stereo-seq", "label": "V1.2", "name_words": ["v1.2"]}])
    with open(mine, "w") as fh:
        fh.write(miniyaml.dump({"technology": T}))
    assert S.technology_name("Stereo-seq", "Mouse kidney V1.2 fresh frozen", "ste-kid", 0, mine) == \
        "Stereo-seq V1.2 FF"
    assert S.technology_name("Stereo-seq", "Mouse kidney V1.2 fresh frozen", "ste-kid") == "Stereo-seq FF", \
        "the default settings are not changed by a user's file"
    assert "was not found" in raises(lambda: S.technology_name("X", "", "", 0, os.path.join(TMP, "none.yaml")))
    # the survey names it the same way
    r = S.classify(row("ste-kid", "Stereo-seq", "kidney", name="Mouse kidney V1.2 fresh frozen"), None,
                   S.load_settings(mine))
    assert r["technology"] == "Stereo-seq V1.2 FF"


def check_skill_text():
    """The skill sends to a figure only the sets that meet the figure rule, and says how a prompt states each rule."""
    with open(os.path.join(REPO_ROOT, "skills", "catalog-survey", "SKILL.md"), encoding="utf-8") as fh:
        skill = fh.read()
    assert "A set is where a comparison between platforms can start" not in skill
    intro = skill.split("**Commands.**")[0]
    assert "meets_figure_rule" in intro and "cross-platform-benchmark" in intro, intro
    with open(os.path.join(REPO_ROOT, "skills", "catalog-survey", "reference", "rules.md"), encoding="utf-8") as fh:
        rules = fh.read()
    assert "`--normal-disease VALUE ...`" in rules and "copy all of it" in rules


CHECKS = [check_settings, check_words, check_classify, check_sets, check_stages, check_stage_words,
          check_duplicates_and_parts, check_figure_rule, check_figure_days, check_day_reading, check_rule_values,
          check_skill_text, check_stage_not_stated_counts, check_rules_applied, check_technology_name,
          check_gene_counts, check_script, check_rules_page, check_no_shipped]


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
