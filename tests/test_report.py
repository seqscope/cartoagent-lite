#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order). Transform: author. See
#   PROVENANCE.tsv.
"""report.py: the two files handed over at the end of a session (<name>-summary.html and <name>-results.zip),
with index.html and index.md, from a log and files made here.

Checked: the steps in order with a contents list, the picture inside the page, the caption as HTML under it, the
first rows of a small table, a large table only listed, the printed text of a step, the notes of the agent, a
file written again by a later step, a large picture reduced and marked, smaller previews above the size limit,
nothing fetched from the network and no link to a file, the same page on a second run, the small Markdown
converter; the ZIP (one top folder, the step folders in order, the page, index.md and a list of every file with
its size), the files it leaves out and the option that puts them in, file names that are used twice, the session
name, a note for a step that does not exist, a run that failed, and titles with Markdown signs in index.md.
No network, no punkst.

Run: python3 tests/test_report.py
"""

import base64
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
import zipfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)

from PIL import Image  # noqa: E402  (Pillow comes with matplotlib)

from cartoagent_lite import report as R  # noqa: E402
from cartoagent_lite import session_log as SL  # noqa: E402

TMP = os.path.realpath(tempfile.mkdtemp(prefix="report-test-"))
ROOT = os.path.join(TMP, "results")
DATASET = "s3://toy-bucket/data/toy/catalog.yaml"

CAPTION = """# Toy map: dapi + cells

Layers, bottom to top:

1. `dapi`: the image.
2. `cells`: 12 **cell boundaries**.

To keep in mind:

- A dot is 2 µm wide, *larger* than a molecule.
- Gene names with an underscore stay as they are: HLA_A and t12_f48.
  - a point below a point

| layer | colour |
| --- | --- |
| dapi | `#0f71e2` |

A tag such as <script>alert(1)</script> is shown as text. See [the notes](docs/notes.md) and
[punkst](https://github.com/Yichen-Si/punkst).
"""

NOTES = """# Toy analysis of two regions

The overall summary, with **one** bold word.

## Step 2
The map shows the box. Few molecules.

## Not verified
- The names are drafts.
"""


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return rel


def picture(rel, size=(40, 30), colour=(200, 30, 30)):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.new("RGB", size, colour)
    for i in range(0, min(size), 3):                     # not one flat colour
        im.putpixel((i, i), (0, 0, 255))
    im.save(path)
    return rel


def entry(step, title, folder, files, script="overlay.py", command=None, numbered=True):
    return {"step": step, "time": f"2026-12-02T10:0{step}:00-05:00", "script": script, "command": command,
            "command_line": f"python3 cartoagent_lite/{script} --dataset {DATASET} --out-dir results --step x<{step}>",
            "title": title, "folder": folder, "numbered": numbered,
            "files": [{"path": f, "kind": SL.kind_of(os.path.basename(f))} for f in files], "datasets": [DATASET]}


def make_results():
    shutil.rmtree(ROOT, ignore_errors=True)
    SL.append(ROOT, entry(1, "What the Dataset holds", "01-dataset", [
        write("01-dataset/datasets.show.txt", "model  K\nt12-f48  48\n" + "".join(f"line {i}\n" for i in range(80)))],
        script="datasets.py", command="show"))
    SL.append(ROOT, entry(2, "DAPI & cell outlines", "02-overlay", [
        write("02-overlay/map.overlay.caption.md", CAPTION),
        picture("02-overlay/map.overlay.figure.png"),
        write("02-overlay/map.overlay.legend.tsv", "layer\tname\ndapi\tdapi (image)\ncells\tcell boundaries\n"),
        picture("02-overlay/map.overlay.png", colour=(1, 2, 3)),
        write("02-overlay/map.overlay.png.json", "{}")]))
    rows = "".join(f"roi {i}\tfactor {i}\t{i / 100:.2f}\n" for i in range(20))
    SL.append(ROOT, entry(3, "Factor composition of regions", "03-composition", [
        write("03-composition/m.composition.caption.md", "Composition of 2 regions. Shares are not tests.\n"),
        picture("03-composition/m.composition.png", colour=(30, 200, 30)),
        write("03-composition/m.composition.pdf", "%PDF"),
        write("03-composition/m.composition.settings.txt", "dataset: x\n"),
        write("03-composition/m.composition.tsv", "roi\tname\tfraction\n" + rows),
        write("03-composition/m.long.tsv", "a\tb\n" + "".join(f"long {i}\t{'x' * 90}\n" for i in range(400)))],
        script="composition.py"))
    # two runs into one folder without --step: the second wrote the files of the first again
    files = [picture("plain/again.png", colour=(9, 9, 200)), write("plain/again.caption.md", "The second run.\n")]
    SL.append(ROOT, entry(4, "First run into plain", "plain", files, script="sankey.py", numbered=False))
    SL.append(ROOT, entry(5, "Second run into plain", "plain", files, script="sankey.py", numbered=False))
    write(SL.NOTES_NAME, NOTES)


def embedded(page):
    return [base64.b64decode(b) for b in re.findall(r'src="data:image/png;base64,([A-Za-z0-9+/=]+)"', page)]


def check_markdown():
    h = R.markdown_html(CAPTION, top=4)
    assert "<h4>Toy map: dapi + cells</h4>" in h and "<p>Layers, bottom to top:</p>" in h, h
    assert "<ol><li><code>dapi</code>: the image.</li><li><code>cells</code>: 12 <strong>cell boundaries</strong>." \
           "</li></ol>" in h, h
    assert "<em>larger</em>" in h and "HLA_A and t12_f48." in h and "<em>A" not in h
    assert "<ul><li>a point below a point</li></ul></li></ul>" in h, h
    assert "<table><thead><tr><th>layer</th><th>colour</th></tr></thead><tbody><tr><td>dapi</td><td><code>#0f71e2" \
           "</code></td></tr></tbody></table>" in h, h
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in h and "<script" not in h
    assert 'the notes (<code>docs/notes.md</code>)' in h                      # a path is shown, not linked
    assert '<a href="https://github.com/Yichen-Si/punkst" rel="noreferrer">punkst</a>' in h
    h = R.markdown_html("text\n\n```\na < b\n  **not bold**\n```\n> quoted *words*\n\n## Two\nlast line\nof it")
    assert "<pre><code>a &lt; b\n  **not bold**</code></pre>" in h and "<blockquote><p>quoted <em>words</em></p>" \
        "</blockquote>" in h and "<h4>Two</h4>" in h and "<p>last line of it</p>" in h, h
    assert R.markdown_html("") == "" and R.markdown_html("a | b") == "<p>a | b</p>"
    for odd in ("|", "#", "- ", "```", "1.", "| a |\n| - |", "* * *", "**", "[x](", ">"):   # never loops or fails
        R.markdown_html(odd)
    notes = R.read_notes(os.path.join(ROOT, SL.NOTES_NAME))
    assert notes["title"] == "Toy analysis of two regions" and notes["summary"].startswith("The overall summary")
    assert notes["steps"] == {2: "The map shows the box. Few molecules."}
    assert notes["more"] == [("Not verified", "- The names are drafts.")]


def check_page():
    R.TABLE_BYTES = 20_000                                   # the limit above which a table is only listed
    page_path, zip_path, index_path, md_path = R.build(ROOT, name="toy")
    page = open(page_path, encoding="utf-8").read()
    assert os.path.basename(page_path) == "toy-summary.html" and os.path.dirname(page_path) == ROOT
    assert os.path.basename(zip_path) == "toy-results.zip" and os.path.basename(index_path) == "index.html"
    assert open(index_path, encoding="utf-8").read() == page          # the old name holds the same page
    assert R.page_problems(page) == []
    assert "All the files are in <code>toy-results.zip</code>; a path on this page is the file's place inside " \
           "that ZIP." in page
    assert page.startswith("<!DOCTYPE html>") and "<title>Toy analysis of two regions</title>" in page
    assert f"<li><code>{DATASET}</code></li>" in page and page.count(f"<li><code>{DATASET}") == 1
    assert "prefers-color-scheme: dark" in page
    # in order, with a contents list that links to each step
    places = [page.index(f'<section class="step" id="step-{n}">') for n in (1, 2, 3, 4, 5)]
    assert places == sorted(places)
    heads = re.findall(r"<h2>(.*?)</h2>", page)
    assert heads == ["Summary", "1. What the Dataset holds", "2. DAPI &amp; cell outlines",
                     "3. Factor composition of regions", "4. First run into plain", "5. Second run into plain",
                     "Not verified"], heads
    nav = page[page.index("<nav>"):page.index("</nav>")]
    assert re.findall(r'href="#([a-z]+-\d)"', nav) == ["step-1", "step-2", "step-3", "step-4", "step-5", "more-1"]
    assert nav.index("<nav>") < places[0] and '<a href="#step-2">2. DAPI &amp; cell outlines</a>' in nav
    # the pictures are inside the page: the file's own bytes, each once, the bare picture of a figure not shown
    step = {n: page[a:b] for n, a, b in zip((1, 2, 3, 4, 5), places, places[1:] + [len(page)])}
    for n, rel in ((2, "02-overlay/map.overlay.figure.png"), (3, "03-composition/m.composition.png"),
                   (5, "plain/again.png")):
        (data,) = embedded(step[n])
        assert data == open(os.path.join(ROOT, rel), "rb").read(), rel
        assert f'Figure {n}.1 <code>toy-results/{rel}</code>' in step[n]
    assert len(embedded(page)) == 3
    # the caption under its figure, as HTML
    two = step[2]
    assert two.index("<img ") < two.index("<figcaption>") < two.index("</figure>")
    assert "<strong>cell boundaries</strong>" in two and "<h4>Toy map: dapi + cells</h4>" in two
    assert '<div class="note"><p>The map shows the box. Few molecules.</p></div>' in two
    assert "Composition of 2 regions. Shares are not tests." in step[3]
    # tables: the first rows of a small one, a large one only listed
    three = step[3]
    assert "the first 8 of 20 rows" in three and "<td>roi 7</td>" in three and "roi 8" not in three
    assert "<th>fraction</th>" in three and "<td>0.07</td>" in three
    assert "long 3" not in three and "<code>toy-results/03-composition/m.long.tsv</code> <span>table, " in three
    assert "<code>toy-results/03-composition/m.composition.pdf</code> <span>figure, 4 B</span>" in three
    # a figure's legend table is not shown as a table: it is in the list of files
    assert "the first 2 of 2 rows" not in two and "<td>cell boundaries</td>" not in two
    assert "<code>toy-results/02-overlay/map.overlay.legend.tsv</code> <span>table, " in two
    assert R._is_legend("map.factors.legend.tsv") and not R._is_legend("legend.counts.tsv")
    # a caption whose first line repeats the step's title is shown without that line
    assert R._without_title("# DAPI & cell outlines\n\nThe box.\n", "DAPI & cell outlines") == "The box."
    assert R._without_title("**Dapi &  cell outlines.**\nThe box.", "DAPI & cell outlines") == "The box."
    assert R._without_title("# Toy map\n\nThe box.", "DAPI & cell outlines") == "# Toy map\n\nThe box."
    assert R._without_title("One line only", None) == "One line only"
    assert "<code>toy-results/02-overlay/map.overlay.png</code> <span>figure, " in two
    # a step that prints, the command in a block that opens on a click, the notes
    one = step[1]
    assert "<pre>model  K\nt12-f48  48\nline 0\n" in one and "line 57" in one and "line 58\n" not in one and \
        "… 22 more lines in the file" in one, one[:600]
    assert "<code>datasets.py show</code> · 2026-12-02 10:01 · files in <code>toy-results/01-dataset/</code>" in one
    assert '<details><summary>Command</summary><pre class="wrap">python3 cartoagent_lite/datasets.py --dataset ' \
           f"{DATASET} --out-dir results --step x&lt;1&gt;</pre></details>" in one
    assert "<h2>Summary</h2><p>The overall summary, with <strong>one</strong> bold word.</p>" in page
    assert "<li>The names are drafts.</li>" in page[page.index('id="more-1"'):]
    # a file a later step wrote again is shown there only
    assert "written again in step 5" in step[4] and "<img" not in step[4] and "The second run." in step[5]
    # a local page: no script, nothing fetched
    assert "<script" not in page and "<link" not in page and "@import" not in page and "url(" not in page
    assert re.findall(r'src="(?!data:image/)[^"]*"', page) == [], "a picture is not inside the page"
    assert re.findall(r'href="(?!#)[^"]*"', page) == ['href="https://github.com/Yichen-Si/punkst"']   # the caption's
    # index.md: the same content and order, the pictures as links
    md = open(md_path, encoding="utf-8").read()
    assert md.startswith("# Toy analysis of two regions\n") and f"- `{DATASET}`" in md
    heads = re.findall(r"(?m)^## (.*)$", md)
    assert heads == ["Summary", "Contents", "1. What the Dataset holds", "2. DAPI & cell outlines",
                     "3. Factor composition of regions", "4. First run into plain", "5. Second run into plain",
                     "Not verified"], heads
    assert "![Figure 2.1](<02-overlay/map.overlay.figure.png>)" in md and "### Toy map: dapi + cells" in md
    assert "| roi 0 | factor 0 | 0.00 |" in md and "roi 8" not in md and "12 **cell boundaries**" in md
    assert "data:image" not in md and "The map shows the box." in md
    # a second run writes the same page, and says which two files to hand over, by their full paths
    first = [open(p, "rb").read() for p in (page_path, index_path, md_path)]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = R.main([ROOT, "--name", "toy"])
    lines = out.getvalue().splitlines()
    assert code == 0 and err.getvalue() == "", err.getvalue()
    assert lines[0].startswith(f"summary page: {page_path} (") and lines[0].endswith(", 3 figures inside)"), lines
    assert lines[1].startswith(f"full results: {zip_path} (") and lines[1].endswith(" files)"), lines
    assert lines[2] == f"also written: {index_path}, {md_path}", lines
    assert lines[3] == "Hand over the first two files, by these full paths. Nothing was uploaded.", lines
    assert lines[4] == "note: no '## Step N' text in the notes for steps 1, 3, 4, 5.", lines
    assert [open(p, "rb").read() for p in (page_path, index_path, md_path)] == first
    assert sorted(n for n in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, n))) == [
        "index.html", "index.md", SL.NOTES_NAME, SL.LOG_NAME, "toy-results.zip", "toy-summary.html"]
    assert len(SL.read_log(ROOT)) == 5                        # the report is not a step
    # another session name: the two files of the earlier name are removed, a file of the user's is not
    write("mine-summary.html", "<html>my own page</html>")
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--name", "second run!"]) == 0
    names = sorted(n for n in os.listdir(ROOT) if n.endswith((".html", ".zip")))
    assert names == ["index.html", "mine-summary.html", "second-run-results.zip", "second-run-summary.html"], names
    os.remove(os.path.join(ROOT, "mine-summary.html"))
    # the name when none is given: the folder (with the one above a folder called results) and the first day
    assert R.session_name(ROOT, SL.read_log(ROOT)) == f"{os.path.basename(TMP)}-results-20261202-1001"
    assert R.session_name(os.path.join(TMP, "kidney-box"), SL.read_log(ROOT)) == "kidney-box-20261202-1001"
    assert R.session_name(ROOT, [{"step": 1}]) == f"{os.path.basename(TMP)}-results"
    # two folders of one name: the same name only when the first steps began in the same minute
    later = [dict(SL.read_log(ROOT)[0], time="2026-12-02T10:02:59-05:00")]
    assert R.session_name("/a/projB/results/kidney", later) == "kidney-20261202-1002" != \
        R.session_name("/a/projA/results/kidney", SL.read_log(ROOT))
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--name", "toy"]) == 0


def check_zip():
    """One top folder; the page, index.md, the notes, the log and the list of files; the step folders in order."""
    zip_path = os.path.join(ROOT, "toy-results.zip")
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        assert z.testzip() is None and all(n.startswith("toy-results/") for n in names), names
        assert names[:5] == [f"toy-results/{n}" for n in ("toy-summary.html", "index.md", SL.LOG_NAME, SL.NOTES_NAME,
                                                          "MANIFEST.tsv")], names[:5]
        rest = names[5:]
        assert rest == sorted(rest) and [n.split("/")[1] for n in rest] == \
            ["01-dataset"] + ["02-overlay"] * 5 + ["03-composition"] * 6 + ["plain"] * 2, rest
        assert "toy-results/index.html" not in names and not any(n.endswith(".zip") for n in names)
        page = z.read("toy-results/toy-summary.html").decode("utf-8")
        assert page == open(os.path.join(ROOT, "toy-summary.html"), encoding="utf-8").read()
        assert z.read("toy-results/02-overlay/map.overlay.figure.png") == \
            open(os.path.join(ROOT, "02-overlay", "map.overlay.figure.png"), "rb").read()
        # the list of files: every file of the ZIP but the list itself, with its size
        rows = [r.split("\t") for r in z.read("toy-results/MANIFEST.tsv").decode("utf-8").splitlines()]
        assert rows[0] == ["path_in_zip", "bytes", "step", "kind", "in_zip", "path_in_results_folder", "note"]
        listed = {r[0]: int(r[1]) for r in rows[1:] if r[4] == "yes"}
        assert sorted(listed) == sorted(n for n in names if n != "toy-results/MANIFEST.tsv")
        assert all(listed[n] == z.getinfo(n).file_size for n in listed)
        steps = {r[0]: r[2] for r in rows[1:]}
        assert steps["toy-results/03-composition/m.composition.tsv"] == "3" and steps["toy-results/plain/again.png"] == "5"
        # index.md of the ZIP: every picture it shows is a file of the ZIP beside it
        md = z.read("toy-results/index.md").decode("utf-8")
        shown = re.findall(r"!\[[^\]]*\]\(<([^>]+)>\)", md)
        assert len(shown) == 3 and all(f"toy-results/{p}" in names for p in shown), shown
        assert "one file: `toy-summary.html`" in md
    # every path the page names is a file of the ZIP
    for path in re.findall(r"<code>(toy-results/[^<]+?[^/])</code>", page):
        assert path in names, path


def check_names_and_large_files():
    """A name used in two step folders gets the folder's name in front inside the ZIP; large files and working
    folders are left out, named, and put in on request."""
    root = os.path.join(TMP, "names", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        for n, folder in ((1, "01-cortex"), (2, "02-medulla")):
            SL.append(root, entry(n, f"Map of region {n}", folder, [
                picture(f"{folder}/map.figure.png", colour=(n * 40, 9, 9)),
                write(f"{folder}/map.caption.md", f"Region {n}.\n"),
                write(f"{folder}/Map.counts.tsv" if n == 2 else f"{folder}/map.counts.tsv", "gene\tn\nA\t1\n"),
                write(f"{folder}/only-{n}.tsv", "a\tb\n1\t2\n")]))
        SL.append(root, entry(3, "A step of its own", "03-alone", [
            write("03-alone/alone.tsv", "a\n1\n"), write("03-alone/deep/a/t.tsv", "a\n1\n"),
            write("03-alone/deep/b/t.tsv", "a\n2\n"), write("03-alone/big.tsv", "x" * 3000),
            write("03-alone/tiles/t1.bin", "tile"), write("03-alone/work/punkst.log", "log")]))
        write("03-alone/not-in-the-log.txt", "kept too\n")
        SL.append(root, entry(4, "A step whose names are its own", "04-solo", [write("04-solo/solo.tsv", "a\n1\n")]))
        os.symlink(os.path.join(root, "03-alone", "alone.tsv"), os.path.join(root, "03-alone", "link.tsv"))
        info = {}
        page_path, zip_path = R.build(root, name="two", large_mb=0.002, report=info)[:2]
        with zipfile.ZipFile(zip_path) as z:
            names = [n[len("two-results/"):] for n in z.namelist()]
            manifest = z.read("two-results/MANIFEST.tsv").decode("utf-8")
            md = z.read("two-results/index.md").decode("utf-8")
        for folder in ("01-cortex", "02-medulla"):               # the whole folder, so the names stay together
            assert f"{folder}/{folder}.map.figure.png" in names and f"{folder}/{folder}.map.caption.md" in names
            assert f"{folder}/{folder}.only-{folder[1]}.tsv" in names and f"{folder}/map.figure.png" not in names
        assert "02-medulla/02-medulla.Map.counts.tsv" in names             # capital letters do not tell names apart
        assert "03-alone/03-alone.alone.tsv" in names and "03-alone/03-alone.not-in-the-log.txt" in names
        assert "03-alone/deep/a/03-alone.deep.a.t.tsv" in names and "03-alone/deep/b/03-alone.deep.b.t.tsv" in names
        assert "04-solo/solo.tsv" in names                 # a folder without a shared name keeps its names
        bare = [n.rsplit("/", 1)[-1].lower() for n in names]
        assert len(bare) == len(set(bare)), sorted(bare)                   # no two files of the ZIP share a name
        assert info["same"] == [] and info["renamed"] == 12 and info["files_in_zip"] == len(names)
        assert "two-results/01-cortex/01-cortex.map.figure.png\t" in manifest and \
            "\t01-cortex/map.figure.png\tname changed: " in manifest
        assert "![Figure 1.1](<01-cortex/01-cortex.map.figure.png>)" in md
        page = open(page_path, encoding="utf-8").read()
        assert "Figure 2.1 <code>two-results/02-medulla/02-medulla.map.figure.png</code>" in page
        assert os.path.isfile(os.path.join(root, "02-medulla", "map.figure.png"))      # on disk nothing is renamed
        md_disk = open(os.path.join(root, "index.md"), encoding="utf-8").read()
        assert "![Figure 2.1](<02-medulla/map.figure.png>)" in md_disk
        # left out: a large file, working folders, a link; each named with the reason
        left = {x["path"]: x["why"] for x in info["left"]}
        assert left == {"03-alone/big.tsv": "larger than 0.002 MB", "03-alone/tiles/t1.bin": "in a working folder",
                        "03-alone/work/punkst.log": "in a working folder",
                        "03-alone/link.tsv": "a link, not a file"}, left
        assert not any(n.endswith(("big.tsv", "t1.bin", "punkst.log", "link.tsv")) for n in names)
        assert "\t3000\t3\ttable\tno\t03-alone/big.tsv\tleft out: larger than 0.002 MB" in manifest
        assert "4 files are not in the ZIP" in page
        assert "<code>03-alone/big.tsv</code> <span>table, 3 kB; not in the ZIP: larger than 0.002 MB</span>" in page
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert R.main([root, "--name", "two", "--large-mb", "0.002"]) == 0
        assert "note: some file names are used in more than one folder; in the ZIP 12 files have their folder's " \
               "name in front" in out.getvalue() and "note: 4 files (" in out.getvalue() and \
               "--include-large puts them in." in out.getvalue(), out.getvalue()
        # on request everything but the link goes in
        info = {}
        zip_path = R.build(root, name="two", large_mb=0.002, include_large=True, report=info)[1]
        with zipfile.ZipFile(zip_path) as z:
            names = [n[len("two-results/"):] for n in z.namelist()]
        assert "03-alone/03-alone.big.tsv" in names and "03-alone/tiles/03-alone.t1.bin" in names and \
            [x["path"] for x in info["left"]] == ["03-alone/link.tsv"]
        # the page alone: no ZIP is written, and the paths are those of the results folder
        os.remove(zip_path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert R.main([root, "--name", "two", "--no-zip"]) == 0
        page = open(page_path, encoding="utf-8").read()
        assert not os.path.exists(zip_path) and "full results:" not in out.getvalue()
        assert "Figure 2.1 <code>02-medulla/map.figure.png</code>" in page and "two-results" not in page
    finally:
        ROOT = saved


def check_notes_failed_runs_and_titles():
    """A note for a step that is not there is shown and warned about; a run that failed is listed apart; a title
    with Markdown signs stays what was written."""
    root = os.path.join(TMP, "odd", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        SL.append(root, entry(1, "Counts_per_region [draft] *new* <b> | # `x`", "01-counts",
                              [write("01-counts/c.tsv", "a\n1\n")]))
        failed = entry(2, "A map that stopped", "failed-02-map", [write("failed-02-map/half.tsv", "a\n1\n"),
                                                                   write("failed-02-map/whole.tsv", "a\n")])
        SL.append(root, dict(failed, failed=True, exit=2))
        SL.append(root, entry(2, "The map, run again", "02-map", [write("02-map/whole.tsv", "a\n1\n")]))
        write(SL.NOTES_NAME, "Summary.\n\n## Step 2\nThe map.\n\n## Step 7\nA note that lost its step.\n\n"
                             "## Not *verified* yet\n- All of it.\n")
        assert [e["step"] for e in SL.read_log(root)] == [1, 2] and SL.next_step(root) == 3
        assert [e["folder"] for e in SL.read_failed(root)] == ["failed-02-map"]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            assert R.main([root, "--name", "odd"]) == 0
        assert err.getvalue() == f"warning: {SL.NOTES_NAME} has a note for step 7, but the log has no step 7; the " \
                                 "note is shown at the end of the page.\n", err.getvalue()
        assert "note: no '## Step N' text in the notes for step 1." in out.getvalue()
        assert "note: 1 run failed after writing files" in out.getvalue()
        page = open(os.path.join(root, "odd-summary.html"), encoding="utf-8").read()
        heads = re.findall(r"<h2>(.*?)</h2>", page)
        assert heads == ["Summary", "1. Counts_per_region [draft] *new* &lt;b&gt; | # `x`", "2. The map, run again",
                         "Note for step 7 (the log has no step 7)", "Not *verified* yet", "Runs that failed"], heads
        assert "<p>A note that lost its step.</p>" in page and '<div class="note"><p>The map.</p></div>' in page
        tail = page[page.index('id="failed"'):]
        assert "A map that stopped" in tail and "<code>odd-results/failed-02-map/</code>" in tail
        assert "They are not steps and have no number, and nothing they wrote is a result." in tail and \
        R.page_problems(page) == []
        md = open(os.path.join(root, "index.md"), encoding="utf-8").read()
        title = "1. Counts\\_per\\_region \\[draft\\] \\*new\\* \\<b\\> \\| \\# \\`x\\`"
        assert f"\n## {title}\n" in md and f"\n- {title}\n" in md, md[:900]
        assert "\n## Not \\*verified\\* yet\n" in md and "\n## Runs that failed\n" in md
        assert "- A map that stopped (`overlay.py` · 2026-12-02 10:02 · files in `failed-02-map/`)" in md
        with zipfile.ZipFile(os.path.join(root, "odd-results.zip")) as z:
            names = z.namelist()                # kept, apart, and without changing the names of the steps
            assert "odd-results/failed-02-map/failed-02-map.half.tsv" in names and \
                "odd-results/02-map/whole.tsv" in names, names
        # what the check of a page finds
        assert R.page_problems('<img alt="x" src="02-map/a.png"><a href="02-map/whole.tsv">t</a>'
                               '<a href="http://example.org/">u</a><script>1</script>') == [
            "a picture is not inside the page: 02-map/a.png",
            "a link leads to a file or an address that is not https: 02-map/whole.tsv",
            "a link leads to a file or an address that is not https: http://example.org/",
            "the page holds script"]
        assert R.inline_html("[old](http://example.org/x)") == "old (<code>http://example.org/x</code>)"
    finally:
        ROOT = saved


def check_options_and_stops():
    # --title wins over the notes; a notes file elsewhere; a step whose file is gone
    other = os.path.join(TMP, "other-notes.md")
    with open(other, "w", encoding="utf-8") as fh:
        fh.write("Only a summary.\n")
    os.remove(os.path.join(ROOT, "03-composition", "m.composition.png"))
    r = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "cartoagent_lite", "report.py"), ROOT, "--title",
                        "Another <title>", "--notes", other], capture_output=True, text=True)
    assert r.returncode == 0 and r.stderr == "", r.stderr
    name = R.session_name(ROOT, SL.read_log(ROOT))
    assert r.stdout.startswith(f"summary page: {os.path.join(ROOT, name)}-summary.html (") and \
        f"\nfull results: {os.path.join(ROOT, name)}-results.zip (" in r.stdout
    # notes without any '## Step N': the reminder names the file (it is printed when it matters most)
    assert f"note: no step has a '## Step N' text in {other}; write the short finding of each step there" in \
        r.stdout and "note: no '## Step N' text in the notes for step" not in r.stdout, r.stdout
    assert not os.path.exists(os.path.join(ROOT, "toy-summary.html"))      # the files of the earlier name are gone
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    assert "<h1>Another &lt;title&gt;</h1>" in page and "<p>Only a summary.</p>" in page and "Not verified" not in page
    assert len(embedded(page)) == 2 and "m.composition.png</code> <span>figure, no longer there</span>" in page
    assert "Composition of 2 regions." in page                 # the caption without its figure is still shown
    # a large picture goes in reduced, and the page says so under its number; the file in the ZIP is the full one
    picture("02-overlay/map.overlay.figure.png", size=(3000, 1500))
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--name", "toy"]) == 0
    page = open(os.path.join(ROOT, "toy-summary.html"), encoding="utf-8").read()
    sizes = sorted(Image.open(io.BytesIO(b)).size for b in embedded(page))
    assert sizes == [(40, 30), (2000, 1000)], sizes
    assert "Shown smaller: 2000 × 1000 pixels, " in page and "(the file: 3000 × 1500 pixels, " in page
    assert "1 of 2 figures are shown smaller: a picture with a side above 2000 pixels, or a file above 1.5 MB, " \
           "is reduced for this page" in page and "The full pictures are in the ZIP at the paths shown." in page
    with zipfile.ZipFile(os.path.join(ROOT, "toy-results.zip")) as z:
        assert Image.open(io.BytesIO(z.read("toy-results/02-overlay/map.overlay.figure.png"))).size == (3000, 1500)
    small = R.picture(os.path.join(ROOT, "plain", "again.png"))
    assert not small["reduced"] and small["was"] == small["now"] == (40, 30)
    # above the size limit: smaller previews, and the page says so
    picture("02-overlay/map.overlay.figure.png", size=(2000, 1000))
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--max-mb", "0.001"]) == 0
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    assert "this page holds smaller previews" in page and "larger than 0.001 MB" in page
    sizes = sorted(Image.open(io.BytesIO(b)).size for b in embedded(page))
    assert sizes == [(40, 30), (600, 300)], sizes
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT]) == 0
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    assert "smaller previews" not in page and (2000, 1000) in [Image.open(io.BytesIO(b)).size for b in embedded(page)]
    # stops: one sentence
    for argv, words in (([os.path.join(TMP, "nothing")], f"There is no {SL.LOG_NAME} with a step in "),
                        ([ROOT, "--notes", os.path.join(TMP, "no.md")], "does not exist.")):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = R.main(argv)
        assert code == 2 and err.getvalue().startswith("error: ") and words in err.getvalue() and \
            err.getvalue().count("\n") == 1 and out.getvalue() == "", err.getvalue()


def _report(root, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), warnings.catch_warnings():
        warnings.simplefilter("error")                   # no warning of Pillow's reaches the user
        code = R.main([root, *argv])
    return code, out.getvalue(), err.getvalue()


def check_what_the_review_found():
    """A picture too large to make smaller, a file dated before 1980, the reminder when no step has a note, text
    that reads like a link, the home folder, a figure in a working folder, a link to a folder, a file of the user's
    named index.html, and a log line whose files have no kind."""
    root = os.path.join(TMP, "review", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        # pictures: one above the cap is named, not put into the page whole; one above Pillow's warning size is
        # made smaller without a warning
        for rel, size in (("01-big/huge.png", (15000, 12000)), ("01-big/wide.png", (9500, 9500))):
            os.makedirs(os.path.join(root, "01-big"), exist_ok=True)
            Image.new("1", size, 1).save(os.path.join(root, rel))
        picture("01-big/small.png")
        SL.append(root, entry(1, "Large pictures", "01-big",
                              ["01-big/huge.png", "01-big/wide.png", "01-big/small.png"]))
        huge = R.picture(os.path.join(root, "01-big", "huge.png"))
        assert huge["uri"] is None and huge["was"] == (15000, 12000) and "15,000 × 12,000 pixels" in huge["why"]
        # without Pillow: a small file goes in as it is, a large one is named, not put in whole
        saved_pil = sys.modules.get("PIL")
        sys.modules["PIL"] = None
        try:
            plain = R.picture(os.path.join(root, "01-big", "small.png"))
            big = R.picture(os.path.join(root, "01-big", "huge.png"), max_bytes=100)
        finally:
            sys.modules["PIL"] = saved_pil
        assert plain["uri"].startswith("data:image/png;base64,") and plain["was"] is None and not plain["reduced"]
        assert big["uri"] is None and "without the Python package Pillow" in big["why"]
        # text that reads like a link, a caption with code, and a path in the user's home folder
        home = os.path.expanduser("~")
        SL.append(root, dict(entry(2, "A table with odd cells", "02-odd", [
            write("02-odd/odd.tsv", 'a\tb\nhref="evil.html"\t<img src="x.png">\n'),
            write("02-odd/odd.caption.md", 'The code `href="zzz"` and [a page](https://example.org/x).\n'),
            picture("02-odd/odd.png"), picture("02-odd/tiles/x.png"), write("02-odd/tiles/t.tsv", "a\n1\n")]),
            command_line=f"python3 {home}/somewhere/cartoagent-lite/cartoagent_lite/overlay.py --out-dir "
                         f"{home}/proj/results --step odd"))
        os.utime(os.path.join(root, "02-odd", "odd.tsv"), (283996800, 283996800))       # 1979-01-01
        # a link to a folder, a file of the user's named index.html, a line whose files have no kind
        os.makedirs(os.path.join(TMP, "review", "outside"), exist_ok=True)
        write("../outside/o.txt", "o\n")
        os.symlink(os.path.join(TMP, "review", "outside"), os.path.join(root, "linked"))
        write("index.html", "<html>my own page</html>")
        with open(os.path.join(root, SL.LOG_NAME), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"step": 3, "script": "x.py", "files": [{"path": write("03-x/a.tsv", "a\n1\n")},
                                                                         {"kind": "table"}, "odd"]}) + "\n")
        code, out, err = _report(root, "--name", "review")
        assert code == 0, err
        page = open(os.path.join(root, "review-summary.html"), encoding="utf-8").read()
        # the picture above the cap: named under its number, the top of the page says so, the page stays small
        one = page[page.index('id="step-1"'):page.index('id="step-2"')]
        assert "Not shown: the picture is 15,000 × 12,000 pixels, above the 100 million pixels" in one and \
            "The file is in the ZIP at the path above." in one
        assert "1 figure is not shown on this page, because it is too large to make smaller here" in page
        assert sorted(Image.open(io.BytesIO(b)).size for b in embedded(page)) == [(40, 30), (40, 30), (40, 30),
                                                                                  (2000, 2000)]
        assert "Shown smaller: 2000 × 2000 pixels" in one and os.path.getsize(os.path.join(root, "review-summary."
                                                                                           "html")) < 2_000_000
        assert "note: 1 figure is too large to show on the page" in out and "Warning" not in err
        # the file dated 1979 is in the ZIP
        with zipfile.ZipFile(os.path.join(root, "review-results.zip")) as z:
            names = z.namelist()
            manifest = z.read("review-results/MANIFEST.tsv").decode("utf-8")
            log = z.read(f"review-results/{SL.LOG_NAME}").decode("utf-8")
            md = z.read("review-results/index.md").decode("utf-8")
        assert "review-results/02-odd/odd.tsv" in names
        # the reminder when no step has a note
        assert f"note: no step has a '## Step N' text in {os.path.join(root, SL.NOTES_NAME)}" in out, out
        # text that reads like a link is not taken for one
        assert R.page_problems(page) == [] and "problems" not in err and "not one file" not in err, err
        assert 'href="evil.html"' in page and re.findall(r'<a href="([^"]*)"', page) == \
            ["#step-1", "#step-2", "#step-3", "https://example.org/x"]
        # the home folder is written ~ in the page, the log of the ZIP and index.md; the log on disk is as it was
        assert home not in page and home not in log and home not in md
        assert "python3 cartoagent_lite/overlay.py --out-dir ~/proj/results --step odd" in page
        assert home in open(os.path.join(root, SL.LOG_NAME), encoding="utf-8").read()
        assert R.hide_home(f"{home}x/a {home}/b {home}") == f"{home}x/a ~/b ~"
        # a figure in a working folder: shown, marked as not in the ZIP; index.md of the ZIP does not link it
        two = page[page.index('id="step-2"'):page.index('id="step-3"')]
        assert "<code>02-odd/tiles/x.png</code> <span class=\"out\">(in the results folder only, not in the ZIP: " \
               "in a working folder)</span>" in two, two[:3000]
        assert "02-odd/tiles/x.png" not in "".join(re.findall(r"!\[[^\]]*\]\(<([^>]+)>\)", md)) and \
            "**Figure 2.2** `02-odd/tiles/x.png` (in the results folder only, not in the ZIP: in a working folder)" \
            in md, md
        # a link to a folder is named, with the reason
        assert "\tno\tlinked/\tleft out: a link to a folder, not a folder" in manifest, manifest
        assert not any("/linked/" in n for n in names)
        # the user's index.html is kept and goes into the ZIP; report.py says so
        assert open(os.path.join(root, "index.html"), encoding="utf-8").read() == "<html>my own page</html>"
        assert "review-results/index.html" in names and "warning: the results folder holds a file index.html " \
            "that report.py did not write; it was left as it is" in err, err
        # the line whose files have no kind: read, the odd items passed over
        assert "<code>review-results/03-x/a.tsv</code>" in page and SL.read_log(root)[-1]["files"] == [
            {"path": "03-x/a.tsv", "kind": "table"}]
        # a file of that name that report.py did not write is never overwritten: one sentence
        write("mine-summary.html", "<html>mine</html>")
        code, out, err = _report(root, "--name", "mine")
        assert code == 2 and err.startswith("error: The results folder already holds mine-summary.html") and \
            err.count("\n") == 1, err
    finally:
        ROOT = saved


def check_a_failed_run_without_step():
    """A run without --step that failed: its files are marked on the page and in MANIFEST.tsv; a file of a step
    that it wrote again is not shown at the step."""
    root = os.path.join(TMP, "failed", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        SL.append(root, entry(1, "A table", "y", [write("y/good.tsv", "a\n1\n"), write("y/both.tsv", "a\n1\n")],
                              numbered=False))
        SL.append(root, dict(entry(2, "A run that stopped", "y", ["y/bad.tsv", "y/both.tsv"], numbered=False),
                             failed=True, exit=2))
        write("y/bad.tsv", "a\n")
        code, out, err = _report(root, "--name", "f")
        assert code == 0, err
        page = open(os.path.join(root, "f-summary.html"), encoding="utf-8").read()
        tail = page[page.index('id="failed"'):]
        assert "It wrote 2 files there, which are not results: <code>f-results/y/bad.tsv</code>, " \
               "<code>f-results/y/both.tsv</code>." in tail, tail
        one = page[page.index('id="step-1"'):page.index('id="failed"')]
        assert "1 file of this step was written again by a run that failed, so it is not shown and is not a result: " \
            "<code>y/both.tsv</code>." in one and "f-results/y/good.tsv" in one
        with zipfile.ZipFile(os.path.join(root, "f-results.zip")) as z:
            rows = {r.split("\t")[0]: r.split("\t") for r in
                    z.read("f-results/MANIFEST.tsv").decode("utf-8").splitlines()}
        assert rows["f-results/y/bad.tsv"][2] == "" and \
            rows["f-results/y/bad.tsv"][6] == "written by a run that failed: not a result"
        assert rows["f-results/y/good.tsv"][2] == "1" and rows["f-results/y/good.tsv"][6] == ""
    finally:
        ROOT = saved


CHECKS = [check_markdown, check_page, check_zip, check_names_and_large_files, check_notes_failed_runs_and_titles,
          check_options_and_stops, check_what_the_review_found, check_a_failed_run_without_step]


def main():
    try:
        make_results()
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_report.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
