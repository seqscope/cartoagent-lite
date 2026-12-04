# Provenance: adapted 2026-12-02 from an earlier private project, scripts/gene_survey.py (the all-catalog survey of the
#   cross-platform gene benchmark, 2026-10-06). Transform: adapt: every rule moved from the code into one settings
#   file (data/catalog_survey.yaml), the index is read with cartostore / parquet_read (no pyarrow, no requests),
#   the reason of every decision is written per Dataset. See PROVENANCE.tsv.
"""catalog_survey — which tissues have comparable Datasets on two or more technologies?

    python3 cartoagent_lite/catalog_survey.py --out-dir results/catalog-survey --work work

It reads the CartoStore index (two small files) and, for every Dataset, the file that lists its genes with their
molecule counts (kept in the working folder, so a second run reads nothing again). It writes into --out-dir:

    survey.tsv            every Dataset: platform, organism and group, tissue as given and as merged, stage,
                          disease, genes, protein channels, molecules, technology, included or excluded, the reason;
                          whether it counts for the figure rule of its set (only those can be panels) and, if not,
                          why; its day (embryonic, fetal); the stage of its set, the rank of its set, the part of
                          the organ a section holds when it holds one part only, and its likely duplicates. The
                          Datasets of the ranked sets come first, in rank order
    survey_sets.tsv       every set (merged tissue x stage x organism group) with its technologies, whether it
                          qualifies and its rank, whether it meets the figure rule and, if not, why; the
                          technologies and Datasets the figure rule counts (of one day, the figure_day, in an
                          embryonic or fetal set), the days of such a set, the Datasets whose stage is not stated,
                          the likely extra copies, and its Datasets
    SURVEY.md             a few lines on the sets that meet the figure rule and those that do not, the ranked sets,
                          the Datasets of each ranked set and of each set that meets the figure rule, the counts per
                          reason, the sets that do not qualify, and the reads that failed
    survey_settings.yaml  the settings this run used (the whole file, after --settings and the options)

No rule is in this code: each one is a setting of the settings file data/catalog_survey.yaml (words that mean
cancer, the protein platforms, the organism groups, the tissue names that are merged, the stages and where a
Dataset with no stated stage goes, the sections of one part of an organ, what makes two Datasets likely copies, what
makes two technologies, the minimum number of technologies, the ranking, and the stricter rule for a set that can
give a figure). `--settings FILE` gives your own: a top-level key of your file replaces the same key of
data/catalog_survey.yaml. Standard library only. Errors are one sentence.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script invocation: put the cartoagent-lite folder on sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cartoagent_lite import cartostore, miniyaml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS = ROOT / "data" / "catalog_survey.yaml"
TOP_KEYS = ("gene_counts_file", "exclude", "organism_groups", "mixed_organism_mark", "tissue_merge", "stages",
            "stage_not_stated_grouped_with", "part_of_organ", "likely_duplicates", "technology",
            "minimum_technologies", "ranking", "known_structures", "same_region", "figure_rule")
# Keys a settings file of an older run lacks (figure_rule, from 2026-12-04): a run with such a file (given with
# --settings) takes them from data/catalog_survey.yaml, which load_settings always reads first.
CRITERIA = ("technologies", "same_region", "whole_transcriptome_reference", "clear_structures",
            "technologies_with_normal_sample", "technologies_whole_organ", "technologies_normal_whole_organ")
FIGURE_KEYS = ("minimum_technologies", "same_region", "one_day_stages", "day_patterns")
RANKING_KEYS = ("order", "whole_transcriptome_min_genes", "same_region_points", "normal_disease")
WHOLE_KEYS = {"ranking": RANKING_KEYS, "figure_rule": FIGURE_KEYS}   # keys whose parts must all be given
JOBS = 4            # parallel reads of the gene count files
TIMEOUT = 60        # seconds per read
# The columns a reader needs first come first: a summary page shows the first 12 columns of a table.
SURVEY_COLUMNS = ("dataset", "name", "platform", "technology", "organism_group", "tissue", "stage", "set_stage",
                  "decision", "counts_for_figure", "disease", "likely_duplicates", "organ_part", "day",
                  "platform_chemistry", "preparation", "organism", "tissue_given", "n_genes_index", "n_rna_genes",
                  "n_protein_channels", "n_molecules", "rule", "reason", "address", "stage_from", "set_rank")
SET_COLUMNS = ("rank", "tissue", "stage", "organism_group", "qualifies", "meets_figure_rule", "n_technologies",
               "n_figure_technologies", "figure_day", "same_region", "figure_rule_failed", "figure_technologies",
               "figure_datasets", "days", "n_technologies_normal_whole_organ", "n_stage_not_stated",
               "n_likely_extra_copies", "n_technologies_whole_organ", "n_technologies_normal", "n_datasets",
               "technologies_normal_whole_organ", "technologies_part_only", "whole_transcriptome_reference",
               "clear_structures", "structures", "technologies", "note", "datasets")
STAGE_RULE_KEYS = ("stage", "words", "whole_words", "patterns", "organism_groups", "unless_words")


class SurveyError(ValueError):
    """Something the user can fix; str(e) is one plain sentence."""


# ---------------------------------------------------------------- settings

def load_settings(user=None, base=None):
    """The settings of a run: data/catalog_survey.yaml (or `base`), with every top-level key of the user's file
    in place of the same key there."""
    def read(path):
        try:
            data = miniyaml.loads_file(str(path))
        except OSError:
            raise SurveyError(f"The settings file {path} was not found.") from None
        except miniyaml.YamlError as e:
            raise SurveyError(f"The settings file {path} is not read: {e}.") from None
        if not isinstance(data, dict):
            raise SurveyError(f"The settings file {path} holds no settings (it must be a list of 'key: value').")
        return data
    S = read(base or DEFAULT_SETTINGS)
    if user:
        mine = read(user)
        unknown = sorted(k for k in mine if k not in TOP_KEYS)
        if unknown:
            raise SurveyError(f"The settings file {user} has a key this script does not know ({unknown[0]}); the "
                              f"keys are {', '.join(TOP_KEYS)}.")
        for key, parts in WHOLE_KEYS.items():
            lacks = [p for p in parts if key in mine and (not isinstance(mine[key], dict) or p not in mine[key])]
            if lacks:
                raise SurveyError(f"{key} must hold the keys {', '.join(parts)}, and {key} of the settings file "
                                  f"{user} lacks {', '.join(lacks)}: a top-level key of that file replaces the whole "
                                  f"of the same key of data/catalog_survey.yaml, so copy all of {key} from there and "
                                  f"change only what you need.")
        S.update(mine)
        if "stages" in mine and "figure_rule" not in mine and isinstance(S["figure_rule"], dict):
            # a settings file of an older run has stages of its own and no figure_rule: the figure rule of
            # data/catalog_survey.yaml applies, with only the one-day stages that file has
            names = {str(st.get("stage")) for st in mine["stages"] or [] if isinstance(st, dict)}
            S["figure_rule"] = dict(S["figure_rule"], one_day_stages=[
                st for st in _list(S["figure_rule"].get("one_day_stages")) if st in names])
    return check_settings(S)


def check_settings(S):
    missing = [k for k in TOP_KEYS if k not in S]
    if missing:
        raise SurveyError(f"The settings lack the key {missing[0]}.")
    R = S["ranking"]
    if not isinstance(R, dict) or any(k not in R for k in RANKING_KEYS):
        lacks = [k for k in RANKING_KEYS if not isinstance(R, dict) or k not in R]
        raise SurveyError(f"ranking must hold the keys {', '.join(RANKING_KEYS)} (it lacks {', '.join(lacks)}).")
    order = R.get("order") or []
    bad = [c for c in order if c not in CRITERIA]
    if bad or not order:
        raise SurveyError(f"ranking.order names a criterion this script does not know ({bad[0] if bad else 'none'}); "
                          f"the criteria are {', '.join(CRITERIA)}.")
    try:
        if int(S["minimum_technologies"]) < 1:
            raise ValueError
    except (TypeError, ValueError):
        raise SurveyError("minimum_technologies must be a whole number of 1 or more.") from None
    F = S["figure_rule"]
    if not isinstance(F, dict) or any(k not in F for k in FIGURE_KEYS):
        raise SurveyError(f"figure_rule must hold the keys {', '.join(FIGURE_KEYS)}.")
    unknown = sorted(k for k in F if k not in FIGURE_KEYS)
    if unknown:
        raise SurveyError(f"figure_rule has a key this script does not know ({unknown[0]}); the keys are "
                          f"{', '.join(FIGURE_KEYS)}.")
    try:
        if int(F["minimum_technologies"]) < 1:
            raise ValueError
    except (TypeError, ValueError):
        raise SurveyError("figure_rule.minimum_technologies must be a whole number of 1 or more.") from None
    if not _list(F["same_region"]):
        raise SurveyError("figure_rule.same_region must name at least one value of same_region (such as same).")
    values = list(dict.fromkeys([str(j.get("value")) for j in S["same_region"] or [] if isinstance(j, dict)]
                                + [str(k) for k in (R.get("same_region_points") or {})] + ["not judged"]))
    for v in _list(F["same_region"]):
        if v not in values:
            raise SurveyError(f"figure_rule.same_region holds '{v}', which no set can have; the values are "
                              f"{', '.join(values)} (written exactly so).")
    stages = S["stages"] or []
    for st in stages:
        bad = sorted(k for k in (st if isinstance(st, dict) else {"": 0}) if k not in STAGE_RULE_KEYS)
        if bad or not isinstance(st, dict) or "stage" not in st:
            raise SurveyError(f"A rule of stages has a key this script does not know ({bad[0] if bad else 'no stage'}); "
                              f"the keys are {', '.join(STAGE_RULE_KEYS)}.")
    names = list(dict.fromkeys(str(st["stage"]) for st in stages))
    joins = _text(S.get("stage_not_stated_grouped_with"))
    if joins and joins not in names:
        raise SurveyError(f"stage_not_stated_grouped_with is '{joins}', which is not a stage of the settings; give one "
                          f"of {', '.join(names)}, or \"\" for sets of their own.")
    for st in _list(F["one_day_stages"]):
        if st not in names:
            raise SurveyError(f"figure_rule.one_day_stages names '{st}', which is not a stage of the settings; give "
                              f"stages of {', '.join(names)}, or none to compare all days together.")
    for p in F["day_patterns"] or []:
        pattern = p.get("pattern") if isinstance(p, dict) else p
        if isinstance(p, dict) and (sorted(p) != ["pattern", "unit"] or not str(p.get("unit") or "")):
            raise SurveyError("Each line of figure_rule.day_patterns is a pattern, or holds the keys unit and "
                              "pattern.")
        try:
            groups = re.compile(str(pattern)).groups
        except re.error:
            raise SurveyError(f"figure_rule.day_patterns holds a pattern that is not a regular expression "
                              f"({pattern}).") from None
        if isinstance(p, dict) and not groups:
            raise SurveyError(f"The pattern of figure_rule.day_patterns with the unit {p['unit']} has no group for "
                              f"the number, such as (\\d+).")
    return S


# ---------------------------------------------------------------- matching words

def _list(v):
    if v is None:
        return []
    return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]


def has(text, words=None, whole_words=None, patterns=None):
    """The first word or whole word of the lists that `text` holds, or the text a pattern found (case ignored),
    or None."""
    t = str(text or "").lower()
    for w in _list(words):
        if w.lower() in t:
            return w
    for w in _list(whole_words):
        if re.search(r"(?<![a-z0-9])" + re.escape(w.lower()) + r"(?![a-z0-9])", t):
            return w
    for p in _list(patterns):
        try:
            m = re.search(p, t)
            if m:
                return m.group(0) or p
        except re.error:
            raise SurveyError(f"The settings hold a pattern that is not a regular expression ({p}).") from None
    return None


def id_parts(dataset_id):
    return [p for p in re.split(r"[-_]", str(dataset_id or "").lower()) if p]


def _text(v):
    return "" if v is None or (isinstance(v, float) and v != v) else str(v).strip()


# ---------------------------------------------------------------- one Dataset

def organism_group(organism, S):
    """(group or None, reason when None)."""
    o = _text(organism)
    mark = str(S.get("mixed_organism_mark") or "")
    if mark and mark in o:
        return None, f"mixed organisms ({o})"
    for g in S["organism_groups"] or []:
        if has(o, g.get("words"), g.get("whole_words"), g.get("patterns")):
            return str(g["group"]), ""
    return None, f"organism in no comparable group ({o or 'not stated'})"


def merged_tissue(tissue, S):
    t = _text(tissue).lower()
    return str((S["tissue_merge"] or {}).get(t, t))


def stage_of(name, dataset_id, S, group=None, skipped=None):
    """(stage, the word or pattern that gave it, or '' when no rule fits and the stage is the last one). A rule
    whose unless_words the text holds is skipped; `skipped`, a list, then gets (stage, text found, unless word)."""
    text = f"{_text(name)} {_text(dataset_id)}"
    last = ""
    for st in S["stages"] or []:
        last = str(st["stage"])
        groups = _list(st.get("organism_groups"))
        if groups and group not in groups:
            continue
        w = has(text, st.get("words"), st.get("whole_words"), st.get("patterns"))
        if w:
            u = has(text, None, st.get("unless_words"))
            if u:
                if skipped is not None:
                    skipped.append((last, w, u))
                continue
            return last, w
    return last, ""


def days_in(name, dataset_id, stage, S):
    """Every day that the name and id of an embryonic or fetal Dataset state, in the order found, each once
    ("E14.5", "GW20", "PCW12"), read with figure_rule.day_patterns, for the stages of figure_rule.one_day_stages;
    [] when none is found or the stage is another one. A line with a unit gives the unit and the number of the
    pattern's first group, with the first other group that matched after a point (".0" is dropped); a plain
    pattern gives the text it found, upper case, with no spaces."""
    F = S["figure_rule"] or {}
    if stage not in _list(F.get("one_day_stages")):
        return []
    text = f"{_text(name)} {_text(dataset_id)}".lower()
    found = []
    for p in F.get("day_patterns") or []:
        unit, pattern = (str(p["unit"]), str(p["pattern"])) if isinstance(p, dict) else (None, str(p))
        try:
            matches = list(re.finditer(pattern, text))
        except re.error:
            raise SurveyError(f"figure_rule.day_patterns holds a pattern that is not a regular expression "
                              f"({pattern}).") from None
        for m in matches:
            if unit is None:
                day = re.sub(r"\s+", "", m.group(0)).upper()
            else:
                part = next((g for g in m.groups()[1:] if g), "").rstrip("0")
                day = f"{unit}{int(m.group(1))}" + (f".{part}" if part else "")
            if day and day not in found:
                found.append(day)
    return found


def day_of(name, dataset_id, stage, S):
    """The one day of an embryonic or fetal Dataset ("E14.5"): '' when its name and id state none, or several
    different ones ("E12 and E14"), or the stage is not one of figure_rule.one_day_stages."""
    days = days_in(name, dataset_id, stage, S)
    return days[0] if len(days) == 1 else ""


def set_stage(stage, stage_from, S):
    """The stage of the set a Dataset goes to: a stage that is not stated goes with the stage the settings name."""
    joins = _text(S.get("stage_not_stated_grouped_with"))
    return joins if joins and not stage_from else stage


def organ_part(tissue, tissue_given, name, S):
    """The part of the organ a section holds when the settings say it holds one part only, else ''."""
    rule = (S.get("part_of_organ") or {}).get(tissue) or {}
    given = _text(tissue_given).lower()
    for w in _list(rule.get("tissue_given")):
        if given == w.lower():
            return w
    return has(name, rule.get("name_words"), rule.get("name_whole_words")) or ""


def technology(platform, name, dataset_id, n_genes, S):
    """(technology, platform + chemistry, preparation or '')."""
    T = S["technology"] or {}
    p, n, parts = _text(platform), _text(name), id_parts(dataset_id)
    chem = ""
    for rule in T.get("chemistry") or []:
        if str(rule.get("platform")) != p:
            continue
        conds = []
        if "id_words" in rule or "name_words" in rule:
            conds.append(bool(has(dataset_id, rule.get("id_words")) or has(n, rule.get("name_words"))))
        if "min_genes" in rule:
            conds.append((n_genes or 0) >= float(rule["min_genes"]))
        if all(conds):
            chem = str(rule["label"])
            break
    prep = ""
    for rule in T.get("preparation") or []:
        if (has(n, rule.get("name_words"), rule.get("name_whole_words"))
                or any(x.lower() in parts for x in _list(rule.get("id_parts")))):
            prep = str(rule["label"])
            break
    pc = " ".join(x for x in (p, chem) if x)
    return (f"{pc} {prep}" if prep else pc), pc, prep


def classify(row, genes, S):
    """One survey row (a dict of SURVEY_COLUMNS) for one row of the index. `genes`: {"rna": n, "protein": n,
    "molecules": n} from the Dataset's gene count file, {"error": reason} when it could not be read, or None."""
    X = S["exclude"] or {}
    C, P = X.get("cancer") or {}, X.get("protein") or {}
    did, name, dis = _text(row.get("id")), _text(row.get("name")), _text(row.get("disease"))
    platform = _text(row.get("platform"))
    N = row.get("N") if isinstance(row.get("N"), dict) else {}
    n_index = int(N.get("n_genes") or 0)
    ok = isinstance(genes, dict) and "error" not in genes
    n_rna = genes["rna"] if ok else None
    n_prot = genes["protein"] if ok else None
    tech, pc, prep = technology(platform, name, did, n_index, S)
    group, why_group = organism_group(row.get("organism"), S)
    skipped = []
    stage, stage_from = stage_of(name, did, S, group, skipped)
    tissue = merged_tissue(row.get("tissue"), S)
    uri = _text(row.get("uri"))
    days = days_in(name, did, stage, S)
    out = {"dataset": did, "name": name, "platform": platform, "technology": tech, "platform_chemistry": pc,
           "preparation": prep, "organism": _text(row.get("organism")), "organism_group": group or "",
           "tissue_given": _text(row.get("tissue")), "tissue": tissue,
           "stage": stage, "disease": dis, "n_genes_index": n_index,
           "n_rna_genes": "" if n_rna is None else n_rna, "n_protein_channels": "" if n_prot is None else n_prot,
           "n_molecules": int(float(N.get("n_count") or 0)),
           "address": f"{uri}/{_text(row.get('yaml')) or 'catalog.yaml'}" if uri else "",
           "stage_from": stage_from, "set_stage": set_stage(stage, stage_from, S), "set_rank": "",
           "organ_part": organ_part(tissue, row.get("tissue"), name, S), "likely_duplicates": "",
           "day": days[0] if len(days) == 1 else "", "counts_for_figure": ""}

    def done(decision, rule, reason):
        out.update(decision=decision, rule=rule, reason=reason)
        return out

    name_wo = name.lower()
    for phrase in _list(C.get("not_the_sample")):
        name_wo = name_wo.replace(phrase.lower(), " ")
    w = has(dis, C.get("words"), C.get("whole_words"), C.get("patterns"))
    if w:
        return done("excluded", "cancer", f"cancer or tumour: the disease field is '{dis}' (word: {w})")
    w = has(name_wo, C.get("words"), C.get("whole_words"), C.get("patterns"))
    if w:
        return done("excluded", "cancer", f"cancer or tumour: the name holds '{w}'")
    last = (id_parts(did) or [""])[-1]
    w = has(last, C.get("id_last_part_words"))
    if w:
        return done("excluded", "label conflict", f"the id ends in '{last}' (word: {w}) while the name and the "
                    f"disease field ('{dis or 'empty'}') do not say cancer: the labels contradict each other")
    if platform in _list(P.get("platforms")):
        return done("excluded", "protein", f"protein-only platform ({platform})")
    w = has(name, P.get("name_words"))
    if w:
        return done("excluded", "protein", f"protein sample: the name holds '{w}'")
    if n_rna == 0:
        return done("excluded", "protein", "no RNA gene: every channel is a protein channel")
    if group is None:
        return done("excluded", "organism", why_group)
    reason = ["included"]
    if n_prot:
        reason.append(f"kept for its RNA part ({n_prot} protein channels not counted)")
    if dis.lower() not in [x.lower() for x in _list((S["ranking"] or {}).get("normal_disease"))]:
        reason.append(f"not a normal sample (disease: {dis or 'not stated'})")
    if isinstance(genes, dict) and "error" in genes:
        reason.append(f"gene counts not read ({genes['error']}): the number of genes is the index's")
    if not stage_from:
        reason.append("stage not stated in the name or id" + (f": put with the {out['set_stage']} Datasets"
                                                              if out["set_stage"] != stage else ""))
    else:
        reason.append(f"stage {stage} (the name or id holds '{stage_from}')")
    for st, w, u in skipped:
        reason.append(f"'{w}' is not read as the stage {st}, since the name or id also holds '{u}'")
    if out["day"]:
        reason.append(f"day {out['day']}")
    elif len(days) > 1:
        reason.append(f"the name or id states several days ({', '.join(days)}): no one day, so it does not count "
                      f"where only Datasets of one day are compared")
    if out["organ_part"]:
        reason.append(f"a section of one part of the {tissue} ({out['organ_part']}): not counted among the "
                      f"technologies that hold the whole {tissue}")
    return done("included", "", "; ".join(reason))


def gene_summary(payload, prefix):
    """{"rna", "protein", "molecules"} of the parsed gene count file (a list of {gene, count} or a dict)."""
    rows = payload
    if isinstance(rows, dict):
        rows = [dict(v, gene=k) if isinstance(v, dict) else {"gene": k} for k, v in rows.items()]
    names, total = [], 0.0
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and r.get("gene", r.get("gn")) is not None:
            names.append(str(r.get("gene", r.get("gn"))))
            c = r.get("count")
            total += c if isinstance(c, (int, float)) and not isinstance(c, bool) else 0
    if not names:
        raise ValueError("no gene in the file")
    n_prot = sum(1 for g in names if prefix and g.lower().startswith(prefix.lower()))
    return {"rna": len(names) - n_prot, "protein": n_prot, "molecules": int(total)}


# ---------------------------------------------------------------- reading the gene count files

def read_gene_counts(rows, S, work, fetcher=None, jobs=JOBS, timeout=TIMEOUT, note=print):
    """{dataset id: gene_summary or {"error": reason}}. Each file is read once and its summary kept in
    <work>/catalog-survey/genes/<id>.json; `note` gets one line per file that could not be read."""
    from cartoagent_lite import bookmark_file as bf
    cache = Path(work) / "catalog-survey" / "genes"
    cache.mkdir(parents=True, exist_ok=True)
    fetch = fetcher or bf.http_fetcher(timeout=timeout)
    name = str(S["gene_counts_file"])
    prefix = str(((S["exclude"] or {}).get("protein") or {}).get("channel_prefix") or "")

    def one(row):
        did = _text(row.get("id"))
        kept = cache / f"{re.sub(r'[^A-Za-z0-9._-]', '_', did)}.json"
        if kept.is_file():
            try:
                got = json.loads(kept.read_text())
                if got.get("file") == name and got.get("prefix") == prefix:
                    return did, got["summary"], True
            except (ValueError, KeyError, AttributeError):
                pass
        url = cartostore.to_https(_text(row.get("uri")).rstrip("/") + "/" + name)
        err = None
        for _ in range(2):
            try:
                summary = gene_summary(json.loads(fetch(url).decode("utf-8")), prefix)
                kept.write_text(json.dumps({"file": name, "prefix": prefix, "summary": summary}))
                return did, summary, False
            except bf.FetchError as e:
                err = f"HTTP {e.status}" if e.status else "no answer"
                if e.status in (403, 404):
                    break
            except (ValueError, UnicodeDecodeError):
                err = "not a gene count file"
                break
        return did, {"error": err}, False

    out, n_cached = {}, 0
    with concurrent.futures.ThreadPoolExecutor(max(1, int(jobs))) as ex:
        for did, summary, cached in ex.map(one, rows):
            out[did] = summary
            n_cached += cached
            if "error" in summary:
                note(f"gene counts not read: {did} ({summary['error']})")
    note(f"gene counts: {len(out)} Datasets, {n_cached} from the working folder, "
         f"{sum(1 for v in out.values() if 'error' in v)} not read")
    return out


# ---------------------------------------------------------------- likely duplicate deposits

def _value(r, col):
    if col == "n_rna_genes" and r.get("n_rna_genes") == "":
        return r.get("n_genes_index")
    return r.get(col)


def _said(cols):
    plain = {"n_rna_genes": "number of genes", "n_molecules": "number of molecules", "n_genes_index":
             "number of genes in the index", "n_protein_channels": "number of protein channels"}
    return ", ".join(plain.get(c, c) for c in cols)


def mark_duplicates(rows, S):
    """Fill `likely_duplicates` of every row that agrees with another row on all the columns of
    likely_duplicates.same (a molecule count of 0 never agrees), and add one sentence to the reason of the
    included ones. Nothing is dropped."""
    cols = _list((S.get("likely_duplicates") or {}).get("same"))
    unknown = [c for c in cols if c not in SURVEY_COLUMNS]
    if unknown:
        raise SurveyError(f"likely_duplicates.same names a column survey.tsv does not have ({unknown[0]}).")
    if not cols:
        return
    groups = {}
    for r in rows:
        if not r.get("n_molecules"):
            continue
        groups.setdefault(tuple(str(_value(r, c)) for c in cols), []).append(r)
    said = _said(cols)
    for rs in groups.values():
        if len(rs) < 2:
            continue
        for r in rs:
            others = sorted(x["dataset"] for x in rs if x is not r)
            r["likely_duplicates"] = ", ".join(others)
            if r["decision"] == "included":
                r["reason"] += (f"; likely the same deposit as {', '.join(others)} (the same {said}): keep one of "
                                f"them for a comparison, or check that they differ")


# ---------------------------------------------------------------- the sets and their rank

def distinct_technologies(rows, S):
    """The technologies of a list of survey rows. With unstated_preparation_counts false, a Dataset whose
    preparation is not stated adds nothing next to Datasets of its platform whose preparation is stated."""
    by = {}
    for r in rows:
        by.setdefault(r["platform_chemistry"], set()).add(r["preparation"])
    counts = bool((S["technology"] or {}).get("unstated_preparation_counts"))
    out = []
    for pc, preps in by.items():
        known = sorted(p for p in preps if p)
        out += [f"{pc} {p}" for p in known]
        if not known or ("" in preps and counts):
            out.append(pc)
    return sorted(out)


def _n_tech(n):
    return f"{n} technolog{'y' if n == 1 else 'ies'}"


def figure_rule(stage, same, rows, normal_whole, S):
    """The figure rule of one set under the settings of figure_rule: enough technologies with a normal section of
    the whole organ (on one day, for a stage of one_day_stages), and a same_region value of the list. A dict:
    meets (bool), failed (why not, in plain words, or ''), days (the days of the set, or ''), day (for a stage of
    one_day_stages: the day with the most such technologies, the one the rule counts; '' when no day reaches the
    minimum), also (other days that reach the minimum too), rows (the Datasets that count), technologies (theirs)
    and n (their number; in a one-day stage with no day chosen, the most technologies on any one day)."""
    F = S["figure_rule"]
    need = int(F["minimum_technologies"])
    passing = _list(F["same_region"])
    failed, days, day, also, counted, best = [], "", "", [], normal_whole, 0
    one_day = stage in _list(F["one_day_stages"])
    if one_day:
        all_days = sorted({r["day"] for r in rows if r["day"]}, key=_day_key)
        no_day = sum(1 for r in rows if not r["day"])
        days = (f"one day: {all_days[0]}" if len(all_days) == 1 else
                f"several days: {', '.join(all_days)}" if all_days else "no day stated")
        if no_day and all_days:
            days += f"; no one day stated for {no_day} Dataset{'s' if no_day != 1 else ''}"
        per_day = {d: distinct_technologies([r for r in normal_whole if r["day"] == d], S)
                   for d in {r["day"] for r in normal_whole if r["day"]}}
        order = sorted(per_day, key=lambda d: (-len(per_day[d]), _day_key(d)))
        day = order[0] if order else ""
        also = [d for d in order[1:] if len(per_day[d]) >= need]
        counted = [r for r in normal_whole if day and r["day"] == day]
        best = len(per_day[day]) if day else 0
        if best < need:
            where = ", ".join(f"{d}: {len(per_day[d])}" for d in sorted(per_day, key=_day_key))
            failed.append(f"at most {_n_tech(best)} with a normal section of the whole organ on any one day "
                          f"({need} needed; sections of different days are not compared"
                          + (f"; technologies per day: {where}" if len(per_day) > 1 else "")
                          + ("; a Dataset with no one day stated is not counted" if no_day else "") + ")")
            day, counted = "", []   # no day is chosen when none reaches the minimum (ties would pick one by chance)
    techs = distinct_technologies(counted, S)
    if not failed and len(techs) < need:
        failed.append(f"only {_n_tech(len(techs))} with a normal sample that is a section of the whole organ "
                      f"({need} needed)")
    if same not in passing:
        failed.append(f"same region is '{same}' (needed: {' or '.join(passing)})")
    return {"meets": not failed, "failed": "; ".join(failed), "days": days, "day": day, "also": also,
            "rows": counted, "technologies": techs, "n": best if one_day else len(techs)}


def _not_counted(r, normal, day, one_day, need):
    """Why a Dataset of a set does not count for the figure rule, in a few words ('' when it counts)."""
    if r["disease"].lower() not in normal:
        return f"not a normal sample (disease: {r['disease'] or 'not stated'})"
    if r["organ_part"]:
        return f"a section of one part of the organ ({r['organ_part']})"
    if one_day and not r["day"]:
        return "no one day stated"
    if one_day and not day:
        return f"day {r['day']}; no one day has {need} technologies with a normal section of the whole organ"
    if one_day and r["day"] != day:
        return f"day {r['day']}; the figure rule counts day {day}"
    return ""


def _day_key(day):
    """Days in order: the letters, then the number ("E9" before "E14.5")."""
    m = re.match(r"([A-Z]*)\s*(\d+(?:\.\d+)?)", day)
    return (m.group(1), float(m.group(2)), day) if m else ("~", 0.0, day)


def build_sets(rows, S):
    """One dict of SET_COLUMNS per set of included Datasets, the qualifying sets first, in rank order."""
    R = S["ranking"] or {}
    normal = [x.lower() for x in _list(R.get("normal_disease"))]
    wt_min = float(R.get("whole_transcriptome_min_genes") or 0)
    points = R.get("same_region_points") or {}
    judged = {(str(j.get("tissue")), str(j.get("stage")), str(j.get("group"))): j for j in S["same_region"] or []}
    groups = {}
    for r in rows:
        if r["decision"] == "included":
            groups.setdefault((r["tissue"], r["set_stage"], r["organism_group"]), []).append(r)
    out = []
    for key, rs in groups.items():
        techs = distinct_technologies(rs, S)
        techs_normal = distinct_technologies([r for r in rs if r["disease"].lower() in normal], S)
        techs_whole = distinct_technologies([r for r in rs if not r["organ_part"]], S)
        normal_whole = [r for r in rs if r["disease"].lower() in normal and not r["organ_part"]]
        techs_nw = distinct_technologies(normal_whole, S)
        j = judged.get(key) or {}
        fig = figure_rule(key[1], str(j.get("value") or "not judged"), rs, normal_whole, S)
        one_day = key[1] in _list(S["figure_rule"]["one_day_stages"])
        for r in rs:
            why = _not_counted(r, normal, fig["day"], one_day, int(S["figure_rule"]["minimum_technologies"]))
            r["counts_for_figure"] = f"no: {why}" if why else "yes"
        days = fig["days"]
        if fig["also"]:
            days += (f"; {' and '.join(fig['also'])} also ha{'s' if len(fig['also']) == 1 else 've'} "
                     f"{S['figure_rule']['minimum_technologies']} or more technologies: the figure rule counts "
                     f"{fig['day']}, the day with the most")
        extra =len({r["dataset"] for r in rs if r["likely_duplicates"]}) - len(
            {frozenset([r["dataset"]] + r["likely_duplicates"].split(", ")) for r in rs if r["likely_duplicates"]})
        wt = any((r["n_rna_genes"] if r["n_rna_genes"] != "" else r["n_genes_index"]) >= wt_min for r in rs)
        known = (S["known_structures"] or {}).get(key[0]) or {}
        value = {"technologies": len(techs), "same_region": float(points.get(str(j.get("value")), 0) or 0),
                 "whole_transcriptome_reference": int(wt), "clear_structures": float(known.get("clear") or 0),
                 "technologies_with_normal_sample": len(techs_normal), "technologies_whole_organ": len(techs_whole),
                 "technologies_normal_whole_organ": len(techs_nw)}
        out.append({"tissue": key[0], "stage": key[1], "organism_group": key[2],
                    "qualifies": "yes" if len(techs) >= int(S["minimum_technologies"]) else "no",
                    "n_technologies": len(techs), "n_technologies_normal": len(techs_normal), "n_datasets": len(rs),
                    "whole_transcriptome_reference": "yes" if wt else "no",
                    "same_region": str(j.get("value") or "not judged"), "clear_structures": known.get("clear", 0),
                    "structures": str(known.get("structures") or ""), "technologies": "; ".join(techs),
                    "note": str(j.get("note") or ""), "datasets": "; ".join(sorted(r["dataset"] for r in rs)),
                    "n_technologies_whole_organ": len(techs_whole),
                    "technologies_part_only": "; ".join(t for t in techs if t not in techs_whole),
                    "n_stage_not_stated": sum(1 for r in rs if not r["stage_from"]),
                    "n_likely_extra_copies": max(0, extra),
                    "n_technologies_normal_whole_organ": len(techs_nw),
                    "technologies_normal_whole_organ": "; ".join(techs_nw),
                    "meets_figure_rule": "yes" if fig["meets"] else "no", "figure_rule_failed": fig["failed"],
                    "days": days, "figure_day": fig["day"], "n_figure_technologies": fig["n"],
                    "figure_technologies": "; ".join(fig["technologies"]),
                    "figure_datasets": "; ".join(sorted(r["dataset"] for r in fig["rows"])),
                    "_score": tuple(-value[c] for c in R["order"])})
    out.sort(key=lambda o: (o["qualifies"] != "yes", o["_score"], o["tissue"], o["organism_group"], o["stage"]))
    rank = 0
    for o in out:
        rank += o["qualifies"] == "yes"
        o["rank"] = rank if o["qualifies"] == "yes" else ""
        del o["_score"]
    return out


def survey(index_rows, gene_counts, S):
    """(survey rows: the included Datasets of the ranked sets first, in rank order, then the others, each part
    sorted by tissue, organism, platform and id; the sets)."""
    rows = [classify(r, gene_counts.get(_text(r.get("id"))), S) for r in index_rows]
    rows.sort(key=lambda r: (r["tissue"], r["organism"], r["platform"], r["dataset"]))
    mark_duplicates(rows, S)
    sets = build_sets(rows, S)
    rank = {(s["tissue"], s["stage"], s["organism_group"]): s["rank"] for s in sets if s["rank"] != ""}
    for r in rows:
        if r["decision"] == "included":
            r["set_rank"] = rank.get((r["tissue"], r["set_stage"], r["organism_group"]), "")
        else:
            r["counts_for_figure"] = "no: excluded"
    rows.sort(key=lambda r: r["set_rank"] if r["set_rank"] != "" else len(sets) + 1)
    return rows, sets


# ---------------------------------------------------------------- writing

def _tsv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r[c]).replace("\t", " ").replace("\n", " ") for c in cols) + "\n")


def figure_rule_words(S):
    """The figure rule of the settings in a few words."""
    F = S["figure_rule"]
    one_day = _list(F["one_day_stages"])
    normal = " or ".join(_list((S["ranking"] or {}).get("normal_disease"))) or "none"
    return (f"at least {_n_tech(int(F['minimum_technologies']))} with a normal sample (disease: {normal}) that is "
            f"a section of the whole organ; same region: {' or '.join(_list(F['same_region']))}"
            + (f"; {' and '.join(one_day)} sets: Datasets of one day" if one_day else ""))


def set_name(s):
    return f"{s['tissue']}, {s['stage']}, {s['organism_group']}"


def in_short(sets, S):
    """The few lines that open SURVEY.md and close the printed summary: how many sets have the minimum number of
    technologies, which meet the figure rule, and why each of the others does not."""
    good = [s for s in sets if s["qualifies"] == "yes"]
    meet = [s for s in sets if s["meets_figure_rule"] == "yes"]
    fail = [s for s in good if s["meets_figure_rule"] != "yes"]
    n_min = int(S["minimum_technologies"])
    L = [f"{len(good)} of {len(sets)} sets have {n_min} or more technologies (setting minimum_technologies).", "",
         f"{len(meet)} set{'s' if len(meet) != 1 else ''} meet{'s' if len(meet) == 1 else ''} the figure rule "
         f"(setting figure_rule: {figure_rule_words(S)})" + (":" if meet else ".")]
    for s in meet:
        line = f"- {set_name(s)}: {_n_tech(s['n_figure_technologies'])} with a normal section of the whole organ"
        if s["figure_day"]:
            line += f" on day {s['figure_day']}"
        line += f" ({s['figure_technologies']})"
        if s["figure_day"] and s["days"] != f"one day: {s['figure_day']}":
            line += f"; only the Datasets of {s['figure_day']} count ({s['days']})"
        if s["qualifies"] != "yes":
            line += (f"; not ranked (fewer than {n_min} technologies in all): its Datasets are listed in SURVEY.md "
                     f"all the same")
        L.append(line)
    if meet:
        L += ["", "Only the Datasets that count for the figure rule can be panels of its figure: column "
                  "counts_for_figure of survey.tsv says yes (or no, and why), and figure_datasets of "
                  "survey_sets.tsv lists them."]
    if fail:
        L += ["", f"{len(fail)} set{'s' if len(fail) != 1 else ''} with {n_min} or more technologies "
                 f"do{'es' if len(fail) == 1 else ''} not meet it:"]
        L += [f"- {set_name(s)}: {s['figure_rule_failed']}" for s in fail]
    return L


def survey_markdown(rows, sets, S, source, settings_names, today=None):
    """The text of SURVEY.md."""
    today = today or datetime.date.today().isoformat()
    inc = [r for r in rows if r["decision"] == "included"]
    by_rule = {}
    for r in rows:
        if r["decision"] == "excluded":
            by_rule[r["rule"]] = by_rule.get(r["rule"], 0) + 1
    words = {"cancer": "cancer or tumour sample (disease field or name)",
             "label conflict": "the id says cancer, the name and disease do not",
             "protein": "protein-only platform or sample, or no RNA gene",
             "organism": "organism in no comparable group, or mixed organisms"}
    normal = [x.lower() for x in _list((S["ranking"] or {}).get("normal_disease"))]
    L = ["# Survey: which tissues have comparable Datasets on two or more technologies", "",
         f"Date: {today}. Index: {source}. {len(rows)} Datasets.", "",
         f"Settings: `survey_settings.yaml` beside this file holds every rule this run used ({settings_names}). "
         "`survey.tsv` gives, for every Dataset, whether it was included and the reason; `survey_sets.tsv` gives "
         "every set.", "", "## In short", ""] + in_short(sets, S) + [
         "", "A set is one merged tissue, one stage and one organism group. Columns meets_figure_rule and "
         "figure_rule_failed of `survey_sets.tsv` say the same for every set.", "", "## Included and excluded", "", "| Decision | Why | Datasets |", "|---|---|---|",
         f"| included | normal sample | {sum(1 for r in inc if r['disease'].lower() in normal)} |",
         f"| included | not a normal sample, and not cancer | "
         f"{sum(1 for r in inc if r['disease'].lower() not in normal)} |"]
    for rule in ("cancer", "label conflict", "protein", "organism"):
        if by_rule.get(rule):
            L.append(f"| excluded | {words[rule]} | {by_rule[rule]} |")
    order = (S["ranking"] or {})["order"]
    L += ["", "## Qualifying sets, ranked", "",
          f"A set is one merged tissue, one stage and one organism group. It qualifies with at least "
          f"{S['minimum_technologies']} technologies among its included Datasets. Ranked by, in this order: "
          f"{', '.join(c.replace('_', ' ') for c in order)}.", "",
          "| Rank | Tissue | Stage | Organisms | Technologies (with a normal sample) | Same region | "
          "Whole-transcriptome reference | Structures (clear 0-2) | Technologies | Technologies with a section of "
          "the whole organ | Datasets with no stated stage | Likely extra copies | Technologies the figure "
          "rule counts | Figure rule |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    good = [s for s in sets if s["qualifies"] == "yes"]
    for s in good:
        whole = str(s["n_technologies_whole_organ"])
        if s["technologies_part_only"]:
            whole += f" (one part only: {s['technologies_part_only']})"
        L.append(f"| {s['rank']} | {s['tissue']} | {s['stage']} | {s['organism_group']} | {s['n_technologies']} "
                 f"({s['n_technologies_normal']}) | {s['same_region']} | {s['whole_transcriptome_reference']} | "
                 f"{s['structures'] or '-'} ({s['clear_structures']}) | {s['technologies']} | {whole} | "
                 f"{s['n_stage_not_stated']} of {s['n_datasets']} | {s['n_likely_extra_copies']} | "
                 f"{s['n_figure_technologies']}{' on ' + s['figure_day'] if s['figure_day'] else ''} | "
                 f"{'meets it' if s['meets_figure_rule'] == 'yes' else 'no: ' + s['figure_rule_failed']} |")
    if not good:
        L.append("| - | no set qualifies | | | | | | | | | | | | |")
    n_unstated = sum(1 for r in inc if not r["stage_from"])
    L += ["", f"Stage: {n_unstated} of the {len(inc)} included Datasets state no stage in their name or id. "
          + unstated_sentence(S) + " Check the stage of the ones you choose."]
    if any(s["technologies_part_only"] for s in good):
        L += ["", "Technologies with a section of the whole organ: a section whose tissue or name says it holds one "
              "part of the organ only (setting part_of_organ) counts in its set, but not in this number."]
    if any(s["n_likely_extra_copies"] for s in good):
        L += ["", "Likely extra copies: Datasets that agree with another one of the set on "
              + _said(_list((S.get("likely_duplicates") or {}).get("same")))
              + " (setting likely_duplicates). None is dropped: see the list below."]
    shown = [s for s in sets if s["qualifies"] == "yes" or s["meets_figure_rule"] == "yes"]
    L += ["", "## The Datasets of each qualifying set, and of each set that meets the figure rule", "",
          "Column 'Counts for the figure rule': yes for a Dataset that the figure rule counts (a normal section of "
          "the whole organ, of the day the rule counts in an embryonic or fetal set); only these can be panels of "
          "the set's figure. The others say why not.", ""]
    for s in shown:
        head = f"{s['rank']}." if s["rank"] != "" else "Not ranked:"
        L += [f"### {head} {s['tissue']}, {s['stage']}, {s['organism_group']}", ""]
        if s["rank"] == "":
            L += [f"Not ranked: {s['n_technologies']} technolog{'y' if s['n_technologies'] == 1 else 'ies'} in "
                  f"all, fewer than {S['minimum_technologies']} (setting minimum_technologies); listed here because "
                  "it meets the figure rule.", ""]
        if s["note"]:
            L += [f"Same region: {s['same_region']} ({s['note']}).", ""]
        if s["meets_figure_rule"] == "yes":
            L += [f"Figure rule: meets it{' on day ' + s['figure_day'] if s['figure_day'] else ''}, with "
                  f"{s['figure_technologies']}.", ""]
        else:
            L += [f"Figure rule: not met: {s['figure_rule_failed']}.", ""]
        L += ["| Technology | Dataset | Stage | Day | Disease | Counts for the figure rule | RNA genes | Molecules | "
              "Address | Note |", "|---|---|---|---|---|---|---|---|---|---|"]
        mine = [r for r in inc if (r["tissue"], r["set_stage"], r["organism_group"]) ==
                (s["tissue"], s["stage"], s["organism_group"])]
        for r in sorted(mine, key=lambda r: (r["counts_for_figure"] != "yes", r["technology"], r["dataset"])):
            n = r["n_rna_genes"] if r["n_rna_genes"] != "" else r["n_genes_index"]
            note = []
            if r["organ_part"]:
                note.append(f"one part only: {r['organ_part']}")
            if r["likely_duplicates"]:
                note.append(f"likely the same as {r['likely_duplicates']}")
            L.append(f"| {r['technology']} | {r['dataset']} | {r['stage']} | {r['day'] or '-'} | "
                     f"{r['disease'] or '-'} | {r['counts_for_figure']} | {n} | {r['n_molecules']} | "
                     f"`{r['address']}` | {'; '.join(note) or '-'} |")
        L.append("")
    dup_groups = sorted({tuple(sorted([r["dataset"]] + r["likely_duplicates"].split(", ")))
                         for r in inc if r["likely_duplicates"]})
    L += ["## Likely duplicate deposits", "",
          "Datasets that agree on " + (_said(_list((S.get("likely_duplicates") or {}).get("same"))) or "nothing")
          + " (setting likely_duplicates). They may be one section deposited twice, or Samples of one Multi-sample "
          "dataset that share one gene count file; none is dropped. Each line has at least one included Dataset.", ""]
    L += [f"- {', '.join(g)}" for g in dup_groups] or ["None."]
    L.append("")
    rest = [s for s in sets if s["qualifies"] != "yes"]
    L += ["## Sets that do not qualify", ""]
    L += [f"- {s['tissue']}, {s['stage']}, {s['organism_group']}: {s['technologies']} ({s['n_datasets']} "
          f"Dataset{'s' if s['n_datasets'] != 1 else ''})" for s in rest] or ["None."]
    failed = [r for r in rows if r["n_rna_genes"] == ""]
    L += ["", "## Gene counts that could not be read", ""]
    L += [f"- {r['dataset']}" for r in failed] or ["None."]
    L += ["", "## What this survey does not check", "",
          "- Whether a section is the tissue its label says: look at its top genes and an overview first.",
          "- Whether the Datasets of a set show the same region: `same_region` is a person's judgement kept in the "
          "settings, and a set with no line is 'not judged'.",
          "- The stage, when the name does not state it, and whether a section holds the whole organ: both are read "
          "from words of the name, the id and the tissue field.",
          "- Names are matched by words, so an unusual name can put a Dataset in the wrong group: read the reason "
          "column of `survey.tsv` for the sets you will use.", ""]
    return "\n".join(L)


def unstated_sentence(S):
    """Where the Datasets that state no stage go, and how survey.tsv shows it: one or two sentences."""
    joins = _text(S.get("stage_not_stated_grouped_with"))
    label = str(((S["stages"] or [{}])[-1] or {}).get("stage") or "")
    if not joins:
        return f"They form sets of their own (stage '{label}')."
    if joins == label:
        return (f"The last rule of stages, which has no words, gives them the stage '{label}' (as in a settings file "
                f"of an older run): they are in the {joins} sets, and only the empty column stage_from of `survey.tsv` "
                f"shows that no stage is stated.")
    return (f"They are put with the {joins} Datasets (column set_stage of `survey.tsv`) and marked '{label}' in the "
            f"column stage and in the tables of SURVEY.md.")


def write_outputs(out_dir, rows, sets, S, source, settings_names):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _tsv(out / "survey.tsv", SURVEY_COLUMNS, rows)
    _tsv(out / "survey_sets.tsv", SET_COLUMNS, sets)
    (out / "SURVEY.md").write_text(survey_markdown(rows, sets, S, source, settings_names), encoding="utf-8")
    (out / "survey_settings.yaml").write_text(
        "# The settings this run of catalog_survey.py used. Each rule is explained in the settings file\n"
        "# data/catalog_survey.yaml of cartoagent-lite and in the rules page of skill catalog-survey.\n" + miniyaml.dump(S), encoding="utf-8")
    return [str(out / n) for n in ("survey.tsv", "survey_sets.tsv", "SURVEY.md", "survey_settings.yaml")]


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        description="Which tissues have comparable Datasets on two or more technologies, and which of these sets "
                    "can give a figure of one structure on several technologies? Reads the CartoStore index and each "
                    "Dataset's gene counts; every rule is a setting of the settings file data/catalog_survey.yaml, "
                    "and the options below set the main ones.")
    p.add_argument("--out-dir", default="results/catalog-survey", help="where the tables, SURVEY.md and the "
                   "settings used are written (default: results/catalog-survey)")
    p.add_argument("--work", default="work", help="working folder; the gene counts read are kept in "
                   "<work>/catalog-survey/ (default: work)")
    p.add_argument("--settings", help="your own settings file: each top-level key in it replaces the same key of "
                   "the settings file data/catalog_survey.yaml")
    p.add_argument("--min-technologies", type=int, help="the fewest technologies a set needs to be listed as "
                   "qualifying and ranked (setting minimum_technologies; 2 in data/catalog_survey.yaml)")
    p.add_argument("--figure-min-technologies", type=int, help="figure rule: the fewest technologies that each "
                   "have a normal sample that is a section of the whole organ (on one day, for an embryonic or "
                   "fetal set) (setting figure_rule.minimum_technologies; 3 in data/catalog_survey.yaml)")
    p.add_argument("--figure-same-region", nargs="+", metavar="VALUE", help="figure rule: the values of the "
                   "column same_region that pass, such as same, partly, 'not judged'; a value no set can have "
                   "stops the run (setting figure_rule.same_region; same in data/catalog_survey.yaml)")
    p.add_argument("--figure-one-day-stages", nargs="*", metavar="STAGE", help="figure rule: the stages whose "
                   "Datasets must be of one day to be compared; give none to compare all days; a word that is not "
                   "a stage of the settings stops the run (setting figure_rule.one_day_stages; embryonic and fetal "
                   "in data/catalog_survey.yaml)")
    p.add_argument("--normal-disease", nargs="+", metavar="VALUE", help="the values of the disease field that "
                   "count as a normal sample, for the figure rule and the ranking, such as normal reactive (setting "
                   "ranking.normal_disease; normal in data/catalog_survey.yaml)")
    p.add_argument("--wt-min-genes", type=int, help="the fewest RNA genes of a whole-transcriptome reference "
                   "(setting ranking.whole_transcriptome_min_genes; 10000 in data/catalog_survey.yaml)")
    p.add_argument("--tissue", help="keep only the Datasets whose merged tissue is this (the rules do not change)")
    p.add_argument("--index", help="a folder or link that holds the two index files (default: CartoStore)")
    p.add_argument("--no-gene-counts", action="store_true", help="do not read the gene count files: protein "
                   "channels are then not seen, and the number of genes is the index's")
    p.add_argument("--jobs", type=int, default=JOBS, help=f"parallel reads of gene count files (default {JOBS})")
    p.add_argument("--timeout", type=float, default=TIMEOUT, help=f"seconds per read (default {TIMEOUT})")
    p.add_argument("--top", type=int, default=10, help="how many ranked sets to print (default 10)")
    return p


def main(argv=None):
    """The script: exit 0 done, 2 a stop (one sentence on stderr after 'error: ')."""
    args = _parser().parse_args(argv)
    try:
        S = load_settings(args.settings)
        names = "the settings file data/catalog_survey.yaml" + (f", with {args.settings}" if args.settings else "")
        if args.min_technologies is not None:
            S["minimum_technologies"] = args.min_technologies
            names += f", --min-technologies {args.min_technologies}"
        F = dict(S["figure_rule"])
        if args.figure_min_technologies is not None:
            F["minimum_technologies"] = args.figure_min_technologies
            names += f", --figure-min-technologies {args.figure_min_technologies}"
        if args.figure_same_region is not None:
            F["same_region"] = list(args.figure_same_region)
            names += f", --figure-same-region {' '.join(args.figure_same_region)}"
        if args.figure_one_day_stages is not None:
            F["one_day_stages"] = list(args.figure_one_day_stages)
            names += f", --figure-one-day-stages {' '.join(args.figure_one_day_stages)}".rstrip()
        S["figure_rule"] = F
        S["ranking"] = dict(S["ranking"])
        if args.normal_disease is not None:
            S["ranking"]["normal_disease"] = [v.strip().lower() for v in args.normal_disease]
            names += f", --normal-disease {' '.join(args.normal_disease)}"
        if args.wt_min_genes is not None:
            S["ranking"]["whole_transcriptome_min_genes"] = args.wt_min_genes
            names += f", --wt-min-genes {args.wt_min_genes}"
        check_settings(S)
        source = cartostore.index_source(args.index)
        index_rows = cartostore.load_index(args.index).datasets()
        if args.tissue:
            index_rows = [r for r in index_rows if merged_tissue(r.get("tissue"), S) == args.tissue.strip().lower()]
            if not index_rows:
                raise SurveyError(f"No Dataset of the index has the merged tissue '{args.tissue}'.")
        print(f"index: {len(index_rows)} Datasets from {source}", flush=True)
        counts = {} if args.no_gene_counts else read_gene_counts(index_rows, S, args.work, jobs=args.jobs,
                                                                 timeout=args.timeout)
        rows, sets = survey(index_rows, counts, S)
        files = write_outputs(args.out_dir, rows, sets, S, source, names)
    except (SurveyError, cartostore.StoreError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    n_inc = sum(1 for r in rows if r["decision"] == "included")
    good = [s for s in sets if s["qualifies"] == "yes"]
    print(f"{n_inc} Datasets included, {len(rows) - n_inc} excluded; {len(good)} of {len(sets)} sets qualify")
    n_unstated = sum(1 for r in rows if r["decision"] == "included" and not r["stage_from"])
    print(f"{n_unstated} included Datasets state no stage in their name or id."
          + (f" {unstated_sentence(S)}" if n_unstated else ""))
    for s in good[:max(0, args.top)]:
        part = (f", {s['n_technologies_whole_organ']} with a section of the whole organ"
                if s["technologies_part_only"] else "")
        print(f"{s['rank']:>3}  {s['tissue']} / {s['stage']} / {s['organism_group']}: {s['n_technologies']} "
              f"technologies{part} ({s['technologies']})")
    for line in in_short(sets, S):
        if line:
            print(line)
    for f in files:
        print(f)
    return 0


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Tissues with Datasets on two or more technologies"))
