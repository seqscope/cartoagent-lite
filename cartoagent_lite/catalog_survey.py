# Provenance: adapted 2026-12-02 from an earlier private project, scripts/gene_survey.py (the all-catalog survey of the
#   cross-platform gene benchmark, 2026-10-06). Transform: adapt: every rule moved from the code into one settings
#   file (data/catalog_survey.yaml), the index is read with cartostore / parquet_read (no pyarrow, no requests),
#   the reason of every decision is written per Dataset. See PROVENANCE.tsv.
"""catalog_survey — which tissues have comparable Datasets on two or more technologies?

    python3 cartoagent_lite/catalog_survey.py --out-dir results/catalog-survey --work work

It reads the CartoStore index (two small files) and, for every Dataset, the file that lists its genes with their
molecule counts (kept in the working folder, so a second run reads nothing again). It writes into --out-dir:

    survey.tsv            every Dataset: platform, organism and group, tissue as given and as merged, stage,
                          disease, genes, protein channels, molecules, technology, included or excluded, the reason
    survey_sets.tsv       every set (merged tissue x stage x organism group) with its technologies, whether it
                          qualifies and its rank, and the ids of its Datasets
    SURVEY.md             the ranked sets with the Datasets of each, the counts per reason, the sets that do not
                          qualify, and the reads that failed
    survey_settings.yaml  the settings this run used (the whole file, after --settings and the options)

No rule is in this code: each one is a setting of data/catalog_survey.yaml (words that mean cancer, the protein
platforms, the organism groups, the tissue names that are merged, what makes two technologies, the minimum of
two, the ranking). `--settings FILE` gives your own: a top-level key of your file replaces the same key of the
shipped one. Standard library only. Errors are one sentence.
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
            "technology", "minimum_technologies", "ranking", "known_structures", "same_region")
CRITERIA = ("technologies", "same_region", "whole_transcriptome_reference", "clear_structures",
            "technologies_with_normal_sample")
JOBS = 4            # parallel reads of the gene count files
TIMEOUT = 60        # seconds per read
SURVEY_COLUMNS = ("dataset", "name", "platform", "technology", "platform_chemistry", "preparation", "organism",
                  "organism_group", "tissue_given", "tissue", "stage", "disease", "n_genes_index", "n_rna_genes",
                  "n_protein_channels", "n_molecules", "decision", "rule", "reason", "address")
SET_COLUMNS = ("rank", "tissue", "stage", "organism_group", "qualifies", "n_technologies",
               "n_technologies_normal", "n_datasets", "whole_transcriptome_reference", "same_region",
               "clear_structures", "structures", "technologies", "note", "datasets")


class SurveyError(ValueError):
    """Something the user can fix; str(e) is one plain sentence."""


# ---------------------------------------------------------------- settings

def load_settings(user=None, shipped=None):
    """The settings of a run: the shipped file, with every top-level key of the user's file in place of the
    shipped one."""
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
    S = read(shipped or DEFAULT_SETTINGS)
    if user:
        mine = read(user)
        unknown = sorted(k for k in mine if k not in TOP_KEYS)
        if unknown:
            raise SurveyError(f"The settings file {user} has a key this script does not know ({unknown[0]}); the "
                              f"keys are {', '.join(TOP_KEYS)}.")
        S.update(mine)
    return check_settings(S)


def check_settings(S):
    missing = [k for k in TOP_KEYS if k not in S]
    if missing:
        raise SurveyError(f"The settings lack the key {missing[0]}.")
    order = (S["ranking"] or {}).get("order") or []
    bad = [c for c in order if c not in CRITERIA]
    if bad or not order:
        raise SurveyError(f"ranking.order names a criterion this script does not know ({bad[0] if bad else 'none'}); "
                          f"the criteria are {', '.join(CRITERIA)}.")
    try:
        if int(S["minimum_technologies"]) < 1:
            raise ValueError
    except (TypeError, ValueError):
        raise SurveyError("minimum_technologies must be a whole number of 1 or more.") from None
    return S


# ---------------------------------------------------------------- matching words

def _list(v):
    if v is None:
        return []
    return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]


def has(text, words=None, whole_words=None, patterns=None):
    """The first word, whole word or pattern of the lists that `text` holds (case ignored), or None."""
    t = str(text or "").lower()
    for w in _list(words):
        if w.lower() in t:
            return w
    for w in _list(whole_words):
        if re.search(r"(?<![a-z0-9])" + re.escape(w.lower()) + r"(?![a-z0-9])", t):
            return w
    for p in _list(patterns):
        try:
            if re.search(p, t):
                return p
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


def stage_of(name, dataset_id, S):
    text = f"{_text(name)} {_text(dataset_id)}"
    last = ""
    for st in S["stages"] or []:
        last = str(st["stage"])
        if len(st) == 1 or has(text, st.get("words"), st.get("whole_words"), st.get("patterns")):
            return last
    return last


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
    uri = _text(row.get("uri"))
    out = {"dataset": did, "name": name, "platform": platform, "technology": tech, "platform_chemistry": pc,
           "preparation": prep, "organism": _text(row.get("organism")), "organism_group": group or "",
           "tissue_given": _text(row.get("tissue")), "tissue": merged_tissue(row.get("tissue"), S),
           "stage": stage_of(name, did, S), "disease": dis, "n_genes_index": n_index,
           "n_rna_genes": "" if n_rna is None else n_rna, "n_protein_channels": "" if n_prot is None else n_prot,
           "n_molecules": int(float(N.get("n_count") or 0)),
           "address": f"{uri}/{_text(row.get('yaml')) or 'catalog.yaml'}" if uri else ""}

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
            groups.setdefault((r["tissue"], r["stage"], r["organism_group"]), []).append(r)
    out = []
    for key, rs in groups.items():
        techs = distinct_technologies(rs, S)
        techs_normal = distinct_technologies([r for r in rs if r["disease"].lower() in normal], S)
        wt = any((r["n_rna_genes"] if r["n_rna_genes"] != "" else r["n_genes_index"]) >= wt_min for r in rs)
        j = judged.get(key) or {}
        known = (S["known_structures"] or {}).get(key[0]) or {}
        value = {"technologies": len(techs), "same_region": float(points.get(str(j.get("value")), 0) or 0),
                 "whole_transcriptome_reference": int(wt), "clear_structures": float(known.get("clear") or 0),
                 "technologies_with_normal_sample": len(techs_normal)}
        out.append({"tissue": key[0], "stage": key[1], "organism_group": key[2],
                    "qualifies": "yes" if len(techs) >= int(S["minimum_technologies"]) else "no",
                    "n_technologies": len(techs), "n_technologies_normal": len(techs_normal), "n_datasets": len(rs),
                    "whole_transcriptome_reference": "yes" if wt else "no",
                    "same_region": str(j.get("value") or "not judged"), "clear_structures": known.get("clear", 0),
                    "structures": str(known.get("structures") or ""), "technologies": "; ".join(techs),
                    "note": str(j.get("note") or ""), "datasets": "; ".join(sorted(r["dataset"] for r in rs)),
                    "_score": tuple(-value[c] for c in R["order"])})
    out.sort(key=lambda o: (o["qualifies"] != "yes", o["_score"], o["tissue"], o["organism_group"], o["stage"]))
    rank = 0
    for o in out:
        rank += o["qualifies"] == "yes"
        o["rank"] = rank if o["qualifies"] == "yes" else ""
        del o["_score"]
    return out


def survey(index_rows, gene_counts, S):
    """(survey rows sorted by tissue, organism, platform and id; the sets)."""
    rows = [classify(r, gene_counts.get(_text(r.get("id"))), S) for r in index_rows]
    rows.sort(key=lambda r: (r["tissue"], r["organism"], r["platform"], r["dataset"]))
    return rows, build_sets(rows, S)


# ---------------------------------------------------------------- writing

def _tsv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r[c]).replace("\t", " ").replace("\n", " ") for c in cols) + "\n")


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
         "every set.", "", "## Included and excluded", "", "| Decision | Why | Datasets |", "|---|---|---|",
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
          "Whole-transcriptome reference | Structures (clear 0-2) | Technologies |", "|---|---|---|---|---|---|---|---|---|"]
    good = [s for s in sets if s["qualifies"] == "yes"]
    for s in good:
        L.append(f"| {s['rank']} | {s['tissue']} | {s['stage']} | {s['organism_group']} | {s['n_technologies']} "
                 f"({s['n_technologies_normal']}) | {s['same_region']} | {s['whole_transcriptome_reference']} | "
                 f"{s['structures'] or '-'} ({s['clear_structures']}) | {s['technologies']} |")
    if not good:
        L.append("| - | no set qualifies | | | | | | | |")
    L += ["", "## The Datasets of each qualifying set", ""]
    for s in good:
        L += [f"### {s['rank']}. {s['tissue']}, {s['stage']}, {s['organism_group']}", ""]
        if s["note"]:
            L += [f"Same region: {s['same_region']} ({s['note']}).", ""]
        L += ["| Technology | Dataset | Disease | RNA genes | Molecules | Address |", "|---|---|---|---|---|---|"]
        mine = [r for r in inc if (r["tissue"], r["stage"], r["organism_group"]) ==
                (s["tissue"], s["stage"], s["organism_group"])]
        for r in sorted(mine, key=lambda r: (r["technology"], r["dataset"])):
            n = r["n_rna_genes"] if r["n_rna_genes"] != "" else r["n_genes_index"]
            L.append(f"| {r['technology']} | {r['dataset']} | {r['disease'] or '-'} | {n} | {r['n_molecules']} | "
                     f"`{r['address']}` |")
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
          "- Names are matched by words, so an unusual name can put a Dataset in the wrong group: read the reason "
          "column of `survey.tsv` for the sets you will use.", ""]
    return "\n".join(L)


def write_outputs(out_dir, rows, sets, S, source, settings_names):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _tsv(out / "survey.tsv", SURVEY_COLUMNS, rows)
    _tsv(out / "survey_sets.tsv", SET_COLUMNS, sets)
    (out / "SURVEY.md").write_text(survey_markdown(rows, sets, S, source, settings_names), encoding="utf-8")
    (out / "survey_settings.yaml").write_text(
        "# The settings this run of catalog_survey.py used. Each rule is explained in data/catalog_survey.yaml\n"
        "# of cartoagent-lite and in the rules page of skill catalog-survey.\n" + miniyaml.dump(S), encoding="utf-8")
    return [str(out / n) for n in ("survey.tsv", "survey_sets.tsv", "SURVEY.md", "survey_settings.yaml")]


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        description="Which tissues have comparable Datasets on two or more technologies? Reads the CartoStore "
                    "index and each Dataset's gene counts; every rule is a setting of data/catalog_survey.yaml.")
    p.add_argument("--out-dir", default="results/catalog-survey", help="where the tables, SURVEY.md and the "
                   "settings used are written (default: results/catalog-survey)")
    p.add_argument("--work", default="work", help="working folder; the gene counts read are kept in "
                   "<work>/catalog-survey/ (default: work)")
    p.add_argument("--settings", help="your own settings file: each top-level key in it replaces the same key of "
                   "the shipped data/catalog_survey.yaml")
    p.add_argument("--min-technologies", type=int, help="the fewest technologies a set needs to qualify "
                   "(default: the settings' minimum_technologies, 2 as shipped)")
    p.add_argument("--wt-min-genes", type=int, help="the fewest RNA genes of a whole-transcriptome reference "
                   "(default: the settings' ranking.whole_transcriptome_min_genes, 10000 as shipped)")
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
        names = "the shipped data/catalog_survey.yaml" + (f", with {args.settings}" if args.settings else "")
        if args.min_technologies is not None:
            S["minimum_technologies"] = args.min_technologies
            names += f", --min-technologies {args.min_technologies}"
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
    for s in good[:max(0, args.top)]:
        print(f"{s['rank']:>3}  {s['tissue']} / {s['stage']} / {s['organism_group']}: {s['n_technologies']} "
              f"technologies ({s['technologies']})")
    for f in files:
        print(f)
    return 0


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Tissues with Datasets on two or more technologies"))
