#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-03 (the cross-platform steps, the session log and the summary
#   page together). Transform: author. Offline: the toy Catalogs and gene tiles of tests/test_platform_panels.py.
"""The cross-platform commands with the session log and report.py, as the commands page of skill
cross-platform-benchmark runs them:

- one set is two steps: genes (by region) with --out-dir results --step NAME, the overview sheet drawn into that
  step's folder with no --step (the same step again, no folder of its own), and draw with --step: the gene table,
  SELECTION.md, the spec and the overview are files of step 1 on the page, and the figure is step 2, a result
  listed under "Main figures", titled from its regions; two panels only stop at the default of three; the
  started spec drawn as it is stops; a region taken out and the figure drawn again into its step keeps the step's
  number and takes the new title;
- a draw with no --out-dir and no --step on the spec inside the gene table's step folder stops with one sentence
  that names that step, and is not filed as that step again;
- several specs with --step: the error of a spec that is not drawn names the spec, and a last line names every
  such spec;
- a spec with one panel is not drawn, and drawn all the same says so;
- the panel labels of a started spec: the technology as the survey names it, never the same label twice, and the
  stop for two equal labels names the label;
- report.py: an unpacked results ZIP gets back the file names the log has; without Pillow the notes say that
  nothing could be made smaller instead of naming sizes; a working picture keeps 600 pixels before result figures
  go below 1400; one file is "1 file", not "1 files".

Run: python3 tests/test_cross_platform_join.py   (needs numpy, pandas, matplotlib and Pillow; no network)
"""

import contextlib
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

from PIL import Image  # noqa: E402

import test_platform_panels as TP  # noqa: E402  (its toy Datasets; its checks are not run here)
from cartoagent_lite import platform_panels as P  # noqa: E402
from cartoagent_lite import report as R  # noqa: E402
from cartoagent_lite import session_log as SL  # noqa: E402

TMP = os.path.realpath(tempfile.mkdtemp(prefix="cross-platform-join-test-"))


def run_script(argv, opener):
    """platform_panels.py as its __main__ runs it (the session log around main), on the toy Datasets. Returns
    (exit code, printed, printed on stderr)."""
    genes, draw, overview = P.run_genes, P.run_draw, P.run_overview
    P.run_genes = lambda args: genes(args, opener=opener)
    P.run_draw = lambda args: draw(args, opener=opener, binary=False)
    P.run_overview = lambda args: overview(args, opener=opener, binary=False)
    saved = list(sys.argv)
    out, err = io.StringIO(), io.StringIO()
    try:
        lines = P._one_step_per_spec(argv)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if lines is None:
                sys.argv[:] = ["platform_panels.py"] + argv
                rc = SL.run(P.main, P.TITLES, role=P.STEP_ROLES)
            else:
                def one(line):
                    sys.argv[:] = ["platform_panels.py"] + line
                    return SL.run(P.main, P.TITLES, role=P.STEP_ROLES)
                rc = P.draw_as_steps(lines, one)
    finally:
        P.run_genes, P.run_draw, P.run_overview = genes, draw, overview
        sys.argv[:] = saved
    return rc, out.getvalue(), err.getvalue()


def check_the_steps_of_the_commands_page():
    """One set, as the commands page says: one working step (the gene table by region, and the overview sheet
    drawn into the same step folder) and one figure step, with every default of the script."""
    cats = TP.three_datasets()
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    root = os.path.join(TMP, "flow", "results")
    work = os.path.join(TMP, "flow", "work")
    rc, out, err = run_script(["genes", "--tissue", "toy kidney", "--datasets", *cats, "--regions",
                               "glomerulus=Nphs2,Ptgds; thick ascending limb=Umod",
                               "--out-dir", root, "--work", work, "--step", "genes"], opener)
    assert rc == 0 and "step 1: Candidate genes in 3 Datasets (glomerulus, thick ascending limb)" in out, (out, err)
    assert "advice: one figure on 3 technologies with glomerulus: Ptgds; thick ascending limb: Umod\n" in out, out
    step = os.path.join(root, "01-genes")
    spec = os.path.join(step, "panels.yaml")
    assert os.path.isfile(spec) and os.path.isfile(os.path.join(step, "SELECTION.md"))

    # the overview sheet of the started spec, drawn into the gene table's folder with no --step: the same step
    rc, out, err = run_script(["overview", "--spec", spec, "--out-dir", step, "--work", work], opener)
    assert rc == 0 and "step 1 again" in out and "Datasets on one sheet" in out, (out, err)
    assert os.path.isfile(os.path.join(step, "overview.png")) and os.path.isfile(os.path.join(step, "overview.md"))
    log = SL.read_log(root)
    assert [(e["step"], e["command"], e.get("role")) for e in log] == [(1, "genes", "working"),
                                                                       (1, "overview", "working")], log
    assert sorted(os.listdir(root)) == ["01-genes", "results.log.jsonl"], "no second folder for the overview"
    # the started spec, drawn as it is, stops before anything is read: its centres are still [0, 0]
    rc, out, err = run_script(["draw", "--spec", spec, "--out-dir", root, "--work", work, "--step", "figure",
                               "--no-field-picture", "--draw-anyway"], opener)
    assert rc == 2 and "is still [0, 0], the value the gene table leaves to be filled in" in err, (out, err)
    assert sorted(n for n in os.listdir(root) if n[:2].isdigit()) == ["01-genes"] and \
        len(SL.read_log(root)) == 2, "a draw that stopped makes no step"
    with open(spec, "w", encoding="utf-8") as fh:       # the agent completes the started spec: the centres
        fh.write(TP.REGION_SPEC)
    # ... and once more with the fields, still the same step
    rc, out, err = run_script(["overview", "--spec", spec, "--out-dir", step, "--name", "fields", "--work", work],
                              opener)
    assert rc == 0 and "step 1 again" in out and os.path.isfile(os.path.join(step, "fields.png")), (out, err)

    # a draw with no --out-dir and no --step must not become "step 1 again" under the gene table's title; it
    # stops before reading anything and says what to give
    rc, out, err = run_script(["draw", "--spec", spec, "--work", work, "--no-field-picture"], opener)
    assert rc == 2 and "again" not in out, (out, err)
    assert err.startswith("error: ") and err.count("\n") == 1, err
    assert "lies in the folder of step 1 (" in err and "--step figure" in err, err
    assert not os.path.exists(os.path.join(step, "figure.png"))
    assert [e["step"] for e in SL.read_log(root)] == [1, 1, 1], "a draw that stopped is no line of the log"

    # the figure: a step of its own, with the role of a result, and the title built from the regions
    rc, out, err = run_script(["draw", "--spec", spec, "--out-dir", root, "--work", work, "--step", "figure",
                               "--no-field-picture"], opener)
    assert rc == 0 and "step 2: toy kidney: glomerulus, thick ascending limb on 3 technologies" in out, (out, err)
    log = SL.read_log(root)
    assert [(e["step"], e["command"], e.get("role")) for e in log][-1] == (2, "draw", "result")
    assert sorted(n for n in os.listdir(root) if n[:2].isdigit()) == ["01-genes", "02-figure"], \
        "one working step and one figure step for the set"
    # drawn again with --only into the figure's own step: the same step, still a result
    rc, out, err = run_script(["draw", "--spec", spec, "--out-dir", os.path.join(root, "02-figure"), "--work", work,
                               "--only", "Platform B, targeted", "--no-field-picture"], opener)
    assert rc == 0 and "step 2 again" in out, (out, err)
    assert SL.read_log(root)[-1].get("role") == "result"
    # two of the three Datasets only: the default of three panels stops the figure, and the option states two
    with open(os.path.join(root, "two.yaml"), "w", encoding="utf-8") as fh:
        fh.write(TP.REGION_SPEC.split("  - label: Platform E")[0])
    rc, out, err = run_script(["draw", "--spec", os.path.join(root, "two.yaml"), "--out-dir", root, "--work", work,
                               "--step", "two", "--no-field-picture"], opener)
    assert rc == 2 and "needs at least 3 (option --min-panels)" in err and err.count("\n") == 1, err
    os.remove(os.path.join(root, "two.yaml"))

    info = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        R.build(root, name="flow", with_zip=False, report=info)
    # the notes of this session are in the earlier format: the steps and their figures are on the record page
    page = open(os.path.join(root, "flow-record.html"), encoding="utf-8").read()
    md = open(os.path.join(root, "index.md"), encoding="utf-8").read()
    assert info["main"] == [2] and "Main figures" in page and info["record_figures"] == 3, info
    for name in ("01-genes/gene_table.tsv", "01-genes/SELECTION.md", "01-genes/panels.yaml", "01-genes/overview.png",
                 "01-genes/fields.png"):
        assert name in md, name
    assert "no longer there" not in md and "\n- 3. " not in md, md[:900]
    assert "\n- 1. Candidate genes in 3 Datasets (glomerulus, thick ascending limb) (working material)\n" in md
    assert "\n- 2. toy kidney: glomerulus, thick ascending limb on 3 technologies\n" in md, md[:900]

    # a region taken out after the check by eye, and the figure drawn once more into its own step: the step keeps
    # its number, and its title is what the figure shows now (not the title that named the region taken out)
    with open(spec, "w", encoding="utf-8") as fh:
        fh.write(TP.REGION_SPEC.split("  - gene: Umod")[0] + "panels:" + TP.REGION_SPEC.split("panels:")[1])
    rc, out, err = run_script(["draw", "--spec", spec, "--out-dir", os.path.join(root, "02-figure"), "--work", work,
                               "--no-field-picture", "--min-regions", "1"], opener)
    assert rc == 0 and "step 2 again: toy kidney: glomerulus on 3 technologies" in out, (out, err)
    assert SL.read_log(root)[-1]["title"] == "toy kidney: glomerulus on 3 technologies"
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        R.build(root, name="flow", with_zip=False, report=info)
    md = open(os.path.join(root, "index.md"), encoding="utf-8").read()
    assert "\n- 2. toy kidney: glomerulus on 3 technologies\n" in md and "\n- 3. " not in md, md[:900]


def check_several_specs_name_the_one_not_drawn():
    cats = TP.datasets()
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    raw = TP._raw_spec()
    base = os.path.join(TMP, "sets")
    good = os.path.join(base, "specs", "glom", "panels.json")
    bad = os.path.join(base, "specs", "nogene", "panels.json")
    for path, spec in ((good, dict(raw, genes=raw["genes"][1:])),      # Ptgds and Umod: on both Datasets
                       (bad, dict(raw, genes=[g for g in raw["genes"] if g["gene"] == "Nphs2"]))):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
    root = os.path.join(base, "results")
    rc, out, err = run_script(["draw", "--spec", bad, good, "--out-dir", root, "--work", os.path.join(base, "work"),
                               "--step", "figure", "--no-field-picture", "--min-panels", "2"], opener)
    lines = err.strip().splitlines()
    assert rc == 2 and len(lines) == 2, err
    assert lines[0].startswith(f"error: {bad}: Not drawn. Nphs2 is not measured on 'Platform B, targeted'"), lines[0]
    assert lines[1].startswith(f"error: 1 of the 2 specs gave no figure ({bad})") and "notes" in lines[1], lines[1]
    assert "step 1: a toy glomerulus on 2 technologies" in out, out
    assert [e["folder"] for e in SL.read_log(root)] == ["01-figure-glom"]
    assert P.SPEC_IN_ERRORS is False, "only while the specs run as steps"


def check_one_panel_is_no_comparison():
    cats = TP.datasets()
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    raw = TP._raw_spec()
    path = os.path.join(TMP, "single", "panels.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(dict(raw, panels=raw["panels"][:1]), fh)
    a = TP.args(spec=path, no_field_picture=True)
    msg = TP.raises(lambda: P.run_draw(a, opener=opener, binary=False))
    assert msg.startswith("Not drawn. The spec has one panel") and "--draw-anyway" in msg, msg
    assert os.listdir(os.path.dirname(path)) == ["panels.json"]
    with contextlib.redirect_stdout(io.StringIO()):
        assert P.run_draw(TP.args(spec=path, no_field_picture=True, draw_anyway=True), opener=opener,
                          binary=False) == 0
    cap = open(os.path.join(TMP, "single", "figure.caption.md"), encoding="utf-8").read()
    assert "**Not a comparison of like with like.** The spec has one panel" in cap, cap[:300]
    assert "in 1 Dataset.**" in cap and "1 Datasets" not in cap
    assert P.TITLES["draw"] == "a toy glomerulus: 1 panel, not a comparison (drawn anyway)", P.TITLES["draw"]
    assert P.STEP_ROLES["draw"] == "working", "a picture that is not a comparison is no main figure"


def check_panel_labels():
    def cat(i):
        return types.SimpleNamespace(address=types.SimpleNamespace(catalog_id=f"set-{i}",
                                                               address=f"s3://b/set-{i}/catalog.yaml"))

    def row(platform, name, n_genes, organism="Homo sapiens"):
        return {"platform": platform, "name": name, "N": {"n_genes": n_genes}, "organism": organism}

    rows = [(cat(1), row("CosMx-SMI", "CosMx 1k human pancreas FFPE", 1000), 1),
            (cat(2), row("CosMx-SMI", "CosMx whole transcriptome pancreas FFPE", 19000), 1),
            (cat(3), row("Xenium", "Xenium pancreas", 377), 1)]
    labels = P.panel_labels(rows)
    assert labels == ["CosMx-SMI 1k FFPE", "CosMx-SMI WTx FFPE", "Xenium"], labels
    twins = [(cat(1), row("Xenium", "a", 377), 1), (cat(2), row("Xenium", "b", 377), 1)]
    assert P.panel_labels(twins) == ["Xenium, set-1", "Xenium, set-2"], P.panel_labels(twins)
    assert P.panel_labels([(cat(4), {}, 1)]) == ["set-4"], "no index row: the Dataset id"
    # the spec the gene table starts is accepted by draw's check of the labels
    spec = P.spec_text("pancreas", rows, ["INS", "GCG"]).replace("center: [0, 0]", "center: [1, 1]") \
        .replace("TODO", "x")
    path = os.path.join(TMP, "labels.yaml")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(spec)
    assert [p["label"] for p in P.load_spec(path)["panels"]] == labels
    raw = TP._raw_spec()
    raw["panels"][1]["label"] = "platform a (whole transcriptome)"
    msg = TP.raises(lambda: P.normalize_spec(raw))
    assert "same label ('platform a (whole transcriptome)'" in msg, msg


def _picture(root, rel, size, seed):
    import numpy as np
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)
    return rel


def _write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return rel


def _entry(step, folder, files, command, role=None):
    e = {"step": step, "time": f"2026-12-03T10:0{step}:00-05:00", "script": "platform_panels.py",
         "command": command, "command_line": "python3 cartoagent_lite/platform_panels.py", "title": f"Step {step}",
         "folder": folder, "numbered": True,
         "files": [{"path": f, "kind": SL.kind_of(os.path.basename(f))} for f in files], "datasets": []}
    if role:
        e["role"] = role
    return e


def check_an_unpacked_zip_builds_its_page():
    root = os.path.join(TMP, "unpacked", "kidney-results")
    a = _picture(root, "01-a/figure.png", (300, 200), 1)
    b = _picture(root, "02-b/figure.png", (300, 200), 2)
    SL.append(root, _entry(1, "01-a", [a, _write(root, "01-a/figure.caption.md", "A.\n")], "draw", "result"))
    SL.append(root, _entry(2, "02-b", [b, _write(root, "02-b/figure.caption.md", "B.\n")], "draw", "result"))
    with contextlib.redirect_stdout(io.StringIO()):
        R.main([root, "--name", "kidney"])
    zipped = os.path.join(root, "kidney-results.zip")
    unpacked = os.path.join(TMP, "unpacked", "copy")
    shutil.unpack_archive(zipped, unpacked)
    top = os.path.join(unpacked, "kidney-results")
    assert os.path.isfile(os.path.join(top, "01-a", "01-a.figure.png")), sorted(os.listdir(os.path.join(top, "01-a")))
    _picture(top, "02-b/02-b.extra.png", (10, 10), 3)        # a file no step lists keeps its name
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([top, "--name", "again", "--no-zip"]) == 0
    said = out.getvalue()
    assert "unpacked results ZIP: 4 files had their folder's name in front" in said, said
    assert os.path.isfile(os.path.join(top, "01-a", "figure.png")) and \
        os.path.isfile(os.path.join(top, "02-b", "02-b.extra.png"))
    page = open(os.path.join(top, "again-record.html"), encoding="utf-8").read()
    assert page.count("<img ") == 2 and "no longer there" not in page
    # a second run has nothing to give back; a results folder that is not an unpacked ZIP is left alone
    assert R.names_back(top) == 0 and R.names_back(root) == 0


def check_without_pillow_and_the_notes():
    root = os.path.join(TMP, "nopil", "results")
    big = _picture(root, "02-fig/figure.png", (1100, 700), 5)            # a file above 1.5 MB
    assert os.path.getsize(os.path.join(root, big)) > R.FIGURE_BYTES
    small = [_picture(root, f"01-over/w{k}.png", (240, 160), 10 + k) for k in range(4)]
    res = _picture(root, "03-fig/figure.png", (400, 300), 7)
    SL.append(root, _entry(1, "01-over", small, "overview", "working"))
    SL.append(root, _entry(2, "02-fig", [big, _write(root, "02-fig/figure.caption.md", "Big.\n")], "draw", "result"))
    SL.append(root, _entry(3, "03-fig", [res, _write(root, "03-fig/figure.caption.md", "Res.\n")], "draw", "result"))
    room = (sum(os.path.getsize(os.path.join(root, p)) for p in small + [res]) * 4 / 3 + 60_000) / 1024 / 1024
    saved = sys.modules.get("PIL", "absent")
    sys.modules["PIL"] = None                         # import PIL now fails, as where Pillow is not installed
    out, err = io.StringIO(), io.StringIO()
    try:
        assert not R.has_pillow()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            assert R.main([root, "--name", "nopil", "--no-zip", "--max-mb", f"{room * 0.9:.4f}"]) == 0
    finally:
        if saved == "absent":
            del sys.modules["PIL"]
        else:
            sys.modules["PIL"] = saved
    said = out.getvalue()
    page = open(os.path.join(root, "nopil-record.html"), encoding="utf-8").read()
    head = page[page.index('id="about"'):]                 # the notes on sizes are at the end of the record page
    assert "without the Python package Pillow no picture can be made smaller here" in head, head[-1500:]
    assert "shown at up to" not in head and "shown at up to" not in said, said
    assert "100 million pixels" not in head and "because without the Python package Pillow a file above 1.5 MB" \
        in head, head[-1500:]
    assert "without the Python package Pillow no picture can be made smaller here" in said
    assert "python3 -m pip install pillow" in said
    assert page.count("<img ") >= 1, "the result figure that fits is shown as its file"
    # with Pillow the levels keep working pictures at 600 pixels before result figures go below 1400
    levels = list(R.SIZE_LEVELS)
    assert levels.index((1200, 600)) < min(i for i, (_, w) in enumerate(levels) if 0 < w < 600)
    assert all(r >= w for r, w in levels)


def check_one_file_is_one_file():
    root = os.path.join(TMP, "words", "results")
    SL.append(root, _entry(1, "01-a", [_write(root, "01-a/a.tsv", "x\n1\n"),
                                       _write(root, "01-a/big.tsv", "x\n" + "1\n" * 5000)], "genes"))
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([root, "--name", "words", "--large-mb", "0.005"]) == 0
    said = out.getvalue()
    assert "note: 1 file (" in said and "was left out of the ZIP" in said and "1 files" not in said, said


def check_a_request_is_a_result_step():
    """What the user asked for is done with options alone, run as the script runs, and filed as a result: two
    technologies with the option that states the number, and two conditions on one technology from the gene table
    to the figure, with the spec the gene table started."""
    import json
    cats = TP.many_datasets(2)
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    root = os.path.join(TMP, "request", "results")
    work = os.path.join(TMP, "request", "work")
    two = os.path.join(TMP, "request", "two.json")
    os.makedirs(os.path.dirname(two), exist_ok=True)
    with open(two, "w") as fh:
        json.dump(TP.request_spec(2), fh)
    # without the option the stop says that the number is a default, and names the option
    rc, out, err = run_script(["draw", "--spec", two, "--out-dir", root, "--work", work, "--step", "two",
                               "--no-field-picture"], opener)
    assert rc == 2 and "(option --min-panels)" in err and "is a default for when the user did not say" in err, err
    rc, out, err = run_script(["draw", "--spec", two, "--out-dir", root, "--work", work, "--step", "two",
                               "--no-field-picture", "--min-panels", "2"], opener)
    assert rc == 0 and "Stated: at least 2 technologies (from the option)." in out, (out, err)
    last = SL.read_log(root)[-1]
    assert (last["command"], last.get("role")) == ("draw", "result") and last["title"].endswith("on 2 technologies")
    # conditions: genes --compare condition starts the spec; the agent fills in the centres and the conditions
    real = P.technology_name
    P.technology_name = lambda cat, row, naming=None: "Technology X"
    try:
        rc, out, err = run_script(["genes", "--tissue", "toy", "--datasets", *cats, "--regions",
                                   "region one=G1; region two=G2", "--compare", "condition",
                                   "--out-dir", root, "--work", work, "--step", "genes"], opener)
        assert rc == 0 and "advice: one figure on 2 panels" in out, (out, err)
        spec = os.path.join(root, "02-genes", "panels.yaml")
        text = open(spec, encoding="utf-8").read()
        assert text.count("condition: TODO") == 2 and "compare: condition" in text
        for said in ("normal", "injured"):
            text = text.replace("condition: TODO", f"condition: {said}   #", 1)
        text = text.replace("center: [0, 0]", "center: [60, 70]").replace("marks: TODO", "marks: a toy region") \
            .replace("reference: TODO", "reference: none").replace("field_um: [1500, 1000]", "field_um: [120, 80]")
        with open(spec, "w", encoding="utf-8") as fh:
            fh.write(text)
        rc, out, err = run_script(["draw", "--spec", spec, "--out-dir", root, "--work", work, "--step", "figure",
                                   "--no-field-picture"], opener)
    finally:
        P.technology_name = real
    assert rc == 0, (out, err)
    last = SL.read_log(root)[-1]
    assert (last["command"], last.get("role")) == ("draw", "result"), last
    assert last["title"] == "toy: region one, region two: 2 panels by condition (normal, injured)", last["title"]
    cap = open(os.path.join(root, "03-figure", "figure.caption.md"), encoding="utf-8").read()
    # the index of the toy Datasets gives no disease, so the started labels carry the Dataset id to tell them apart
    assert "**Technology X, toy-m01, normal**" in cap and "**Technology X, toy-m02, injured**" in cap, cap
    assert "Not a comparison" not in cap and "all of one technology (Technology X)" in cap


CHECKS = [check_a_request_is_a_result_step, check_the_steps_of_the_commands_page, check_several_specs_name_the_one_not_drawn,
          check_one_panel_is_no_comparison, check_panel_labels, check_an_unpacked_zip_builds_its_page,
          check_without_pillow_and_the_notes, check_one_file_is_one_file]


def main():
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
        shutil.rmtree(TP.TMP, ignore_errors=True)
    print(f"PASS tests/test_cross_platform_join.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
