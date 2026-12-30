#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-04, from the checks of the earlier tests/test_skill_<name>.py
#   (one file per skill) that compared a skill page with the code. Transform: merge.
"""What a skill page says about a script is what the script has. No check here reads the wording of a page.

- Every option of a skill's own scripts is named on its commands page.
- Every column of a written table is named on the page that describes the table.
- The layer settings, the Bookmark settings keys and the spec of the cross-platform figure that the pages show
  are the ones the code reads.
- Every browser function a CartoScope skill calls is in js/.

tests/test_agent_files.py checks, for every skill, that the scripts, sub-commands and options a page uses exist.

Run: python3 tests/test_skill_pages.py   (needs numpy, pandas, matplotlib and Pillow)
"""

import os
import re
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)
sys.path.insert(0, REPO)

from test_agent_files import OPT, STEP_OPTIONS, all_help  # noqa: E402

# {skill: the scripts whose every option its reference/lite.md names}
OWN = {
    "annotate-factors": ("annotate_labels",),
    "boundary-spread": ("boundary_spread",),
    "catalog-survey": ("catalog_survey",),
    "characterize-programs": ("programs", "hosts", "coloc", "shell_surface", "gene_neighbours"),
    "compare-annotations": ("crosstab", "marker_shares", "sankey"),
    "compare-conditions": ("composition", "explained", "region_de", "sample_de", "samples"),
    "compare-models": ("compare_models", "match_colors", "k_report"),
    "cross-platform-benchmark": ("platform_panels",),
    "gradient-profiles": ("axis_profile", "axis_trace", "distance_profile", "edge_profile"),
    "spatial-maps": ("maps", "overlay", "sample_views"),
    "tissue-domains": ("partition",),
}
# options a page may leave out: every skill's first page says how a Dataset is named
NOT_ON_THE_PAGE = {"compare-annotations": {"--catalog-dir", "--dataset"}}
# options of catalog_survey.py that state no rule of the survey
NO_RULE = {"--help", "--out-dir", "--work", "--tissue", "--index", "--no-gene-counts", "--jobs", "--timeout", "--top"}


def page(skill, *parts):
    with open(os.path.join(REPO, "skills", skill, *parts), encoding="utf-8") as f:
        return f.read()


def check_every_option_is_on_the_page():
    have = all_help({f"cartoagent_lite/{n}.py" for names in OWN.values() for n in names})
    for skill, names in sorted(OWN.items()):
        named = set(OPT.findall(page(skill, "reference", "lite.md")))
        for n in names:
            takes = set().union(*(o for (script, _), o in have.items() if script == f"cartoagent_lite/{n}.py"))
            missing = sorted(takes - named - STEP_OPTIONS - NOT_ON_THE_PAGE.get(skill, set()))
            assert not missing, f"skills/{skill}/reference/lite.md does not name {missing} of {n}.py"
    rules = page("catalog-survey", "reference", "rules.md")
    for opt in sorted(have[("cartoagent_lite/catalog_survey.py", ())] - NO_RULE):
        assert f"`{opt}" in rules, f"skills/catalog-survey/reference/rules.md does not say which rule {opt} states"


def check_every_column_is_on_the_page():
    from cartoagent_lite import boundary_spread, catalog_survey, datasets, dotplot, gene_neighbours, regions
    from cartoagent_lite import platform_panels as P
    dots = page("marker-dotplot", "reference", "dots.md")
    for col in dotplot.TIDY_COLS + dotplot.DETAIL_COLS:
        assert f"`{col}`" in dots, f"marker-dotplot, reference/dots.md: the column {col}"
    lite = page("define-regions", "reference", "lite.md")
    for col in regions.TABLE_COLS:
        assert f"`{col}`" in page("define-regions", "reference", "regions.md") or col in lite, \
            f"define-regions: the column {col}"
    lite = page("boundary-spread", "reference", "lite.md")
    for col in boundary_spread.BAND_COLS + boundary_spread.SUMMARY_COLS:
        assert re.search(rf"(?<!\w){re.escape(col)}(?!\w)", lite), f"boundary-spread: the column {col}"
    lite = page("catalog-survey", "reference", "lite.md")
    for col in catalog_survey.RULE_COLUMNS + catalog_survey.SURVEY_COLUMNS + catalog_survey.SET_COLUMNS:
        assert f"`{col}`" in lite, f"catalog-survey: the column {col}"
    assert str(catalog_survey.load_settings()["gene_counts_file"]) in lite
    lite = page("find-datasets", "reference", "lite.md")
    for col in tuple(datasets.SEARCH_COLUMNS) + ("model", "family", "K", "layers"):
        assert col in lite, f"find-datasets: the column {col}"
    row = [ln for ln in page("characterize-programs", "reference", "lite.md").splitlines()
           if ln.startswith("| `<name>.gene_neighbours.tsv`")]
    assert len(row) == 1, "characterize-programs: one row of the file table for the gene_neighbours table"
    cols = re.findall(r"`([a-z0-9_ ]+)`", row[0].split("radius:", 1)[1])
    assert cols and cols[0].split() == list(gene_neighbours.TABLE_COLS), (cols, gene_neighbours.TABLE_COLS)
    lite = page("cross-platform-benchmark", "reference", "lite.md")
    for col in ("on_panel", "name_in_dataset", "molecules", "rank", "platform", "organism", "disease", "n_genes",
                "n_molecules", "molecules_in_dataset", "molecules_in_field", "role", "relies_on", "state",
                "field_share_dots", "field_share_tissue", "panel_notes", "region"):
        assert f"`{col}`" in lite and (col in P.GENE_TABLE or col in P.COVERAGE), f"cross-platform-benchmark: {col}"


def check_the_figure_spec_on_the_page():
    """The spec that the cross-platform page shows is one the script reads, and the defaults in its options table
    are the script's."""
    from cartoagent_lite import miniyaml
    from cartoagent_lite import platform_panels as P
    lite = page("cross-platform-benchmark", "reference", "lite.md")
    spec = lite.split("```yaml")[1].split("```")[0]
    S = P.normalize_spec(miniyaml.load(spec.replace("[<x>, <y>]", "[10, 20]")))
    assert S["genes"] and S["panels"], "the spec shown has genes and panels"
    for opt, default in (("--min-panels N", P.MIN_PANELS), ("--min-regions N", P.MIN_REGIONS),
                         ("--max-genes N", P.MAX_GENES), ("--genes-per-region N", P.GENES_PER_REGION),
                         ("--compare technology", P.COMPARE[0])):
        assert f"| `{opt}` | {default} |" in lite, f"cross-platform-benchmark: the default of {opt}"


def check_the_layer_settings_on_the_page():
    """Every layer setting the spatial-maps page names is one overlay.py takes, every one it takes is named, and
    the layers shown in its table parse."""
    from cartoagent_lite import overlay
    lite = page("spatial-maps", "reference", "lite.md")
    part = lite.split("## 4 · Several layers in one picture", 1)[1].split("\n## ", 1)[0]
    named = set(re.findall(r"`([a-z]+)=", part))
    takes = {s for v in overlay.SETTINGS.values() for s in v}
    assert named == takes, (sorted(named - takes), sorted(takes - named))
    rows = re.findall(r"^\| [^|]+ \| (`--layer [^|]+`) \|$", part, re.M)
    assert rows, "the table of layers"
    for row in rows:
        for layer in re.findall(r"--layer (\S+?)`?(?= |$)", row.strip("`")):
            overlay.parse_layer(layer.replace("<K>", "1"))


def check_the_bookmark_settings_on_the_page():
    """reference/settings.md lists every key the Bookmark writer reads; the site is set in one place."""
    from cartoagent_lite import bookmark_file as bf
    text = page("cartoscope-bookmark", "reference", "settings.md")
    table = text[text.index("## Keys"):text.index("## ROI files")]
    for key in bf.TOP_KEYS:
        assert f"| `{key}` |" in table, key
    for kind, keys in bf.LAYER_KEYS.items():
        for key in keys:
            if key in ("kind", "id", "opacity", "visible"):
                assert f"| layer `{key}` |" in table, key
            else:
                assert f"| {kind} `{key}` |" in table, (kind, key)
    for key in bf.ROI_KEYS:
        assert f"| roi `{key}` |" in table, key
    with open(os.path.join(REPO, "cartoagent_lite", "bookmark_file.py"), encoding="utf-8") as f:
        src = f.read()
    body = src[src.index('"""', src.index('"""') + 3) + 3:]
    hosts = [line.split("#")[0].strip() for line in body.splitlines() if "cartoscope.app" in line]
    assert hosts == ['SITE_DEFAULT = "https://test.cartoscope.app"'], hosts
    for name in ("playwright_bookmark_upload.js", "playwright_bookmark_download.js"):
        with open(os.path.join(REPO, "js", name), encoding="utf-8") as f:
            js = f.read()
        assert "cartoscope.app" not in js and js.count("__CFG__") == 1, f"{name} takes the site from CFG"


def check_the_browser_functions_exist():
    """Every function of a browser module that a CartoScope skill calls is one the module in js/ has."""
    have = {}
    jsdir = os.path.join(REPO, "js")
    for name in sorted(os.listdir(jsdir)):
        if name.endswith(".js"):
            with open(os.path.join(jsdir, name), encoding="utf-8") as f:
                src = f.read()
            for m in re.finditer(r"window\.(_carto\w+) = \{(.*?)\};", src, re.S):
                have.setdefault(m.group(1), set()).update(re.findall(r"^\s*(\w+)\s*:", m.group(2), re.M))
    for skill in ("cartoscope-roi-geojson", "cartoscope-burst-draw"):
        calls = set(re.findall(r"(_carto\w+)\.(\w+)\(", page(skill, "SKILL.md")))
        assert calls, f"{skill}: SKILL.md calls the browser modules"
        bad = sorted(f"{mod}.{fn}" for mod, fn in calls if fn not in have.get(mod, set()))
        assert not bad, f"{skill}: not in js/: {bad}"


CHECKS = [check_every_option_is_on_the_page, check_every_column_is_on_the_page, check_the_figure_spec_on_the_page,
          check_the_layer_settings_on_the_page, check_the_bookmark_settings_on_the_page,
          check_the_browser_functions_exist]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_skill_pages.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
