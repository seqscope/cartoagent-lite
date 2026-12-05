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
The section "Rules applied" of the notes under the summary, the line printed when it is missing, and a step's
rules_applied.tsv shown in its place.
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
    nav = page[page.index("<nav>"):page.index("</nav>", page.index("<nav>"))]
    # the summary first, then the list of the main figures (the steps whose figure has a caption), then the
    # Dataset, then the contents
    main = page[page.index('<nav class="main">'):page.index("</nav>")]
    assert re.findall(r'href="#([a-z]+-\d)"', main) == ["step-2", "step-3", "step-5"], main
    assert page.index("<h2>Summary</h2>") < page.index('<nav class="main">') < page.index("<p class=\"meta\">Dataset") \
        < page.index("<nav>")
    assert re.findall(r'href="#([a-z]+-\d)"', nav) == ["step-1", "step-2", "step-3", "step-4", "step-5", "more-1"]
    assert nav.index("<nav>") < places[0] and '<a href="#step-2">2. DAPI &amp; cell outlines</a>' in nav
    # the pictures are inside the page: the file's own bytes, each once, the bare picture of a figure not shown
    step = {n: page[a:b] for n, a, b in zip((1, 2, 3, 4, 5), places, places[1:] + [len(page)])}
    for n, rel in ((2, "02-overlay/map.overlay.figure.png"), (3, "03-composition/m.composition.png"),
                   (5, "plain/again.png")):
        (data,) = embedded(step[n])
        assert data == open(os.path.join(ROOT, rel), "rb").read(), rel
        # a figure's label is the title of its step, with the path in small text
        assert re.search(rf'Figure {n}\.1\. [^<]+<span class="path"><code>toy-results/{rel}</code></span>', step[n])
    assert 'Figure 2.1. DAPI &amp; cell outlines<span class="path">' in step[2]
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
    assert heads == ["Summary", "Main figures", "Dataset", "Contents", "1. What the Dataset holds",
                     "2. DAPI & cell outlines",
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
        assert 'Figure 2.1. Map of region 2<span class="path"><code>two-results/02-medulla/02-medulla.map.figure.png</code>' \
            in page, re.findall(r"Figure 2\.1[^<]*", page)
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
        assert '<span class="path"><code>02-medulla/map.figure.png</code>' in page and "two-results" not in page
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
    # the one line on stderr, if any, is the warning about the file that is gone
    assert r.returncode == 0 and all(ln.startswith("warning: 1 file that the log lists is no longer in the results "
                                                   "folder") for ln in r.stderr.splitlines()), r.stderr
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
    # a large main figure goes in whole while the page has room for it: the page uses the room it has
    picture("02-overlay/map.overlay.figure.png", size=(3000, 1500))
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--name", "toy"]) == 0
    page = open(os.path.join(ROOT, "toy-summary.html"), encoding="utf-8").read()
    sizes = sorted(Image.open(io.BytesIO(b)).size for b in embedded(page))
    assert sizes == [(40, 30), (3000, 1500)], sizes
    assert "shown smaller" not in page.lower()
    # a large working picture goes in reduced; one note at the top says so, and no line under each figure
    made, how = R.pictures_for_page(ROOT, [{"path": "02-overlay/map.overlay.figure.png"},
                                           {"path": "plain/again.png"}], results={"plain/again.png"})
    assert how is None and made["02-overlay/map.overlay.figure.png"]["now"] == (2000, 1000) and \
        made["02-overlay/map.overlay.figure.png"]["reduced"] and not made["plain/again.png"]["reduced"]
    note = R._size_note(made, how, 20, "The full pictures are in the ZIP at the paths shown.")
    assert note.startswith("1 of 2 figures is shown smaller than its file: a picture with a side above 2000 pixels, "
                           "or a file above 1.5 MB, is reduced for this page") and note.endswith("paths shown."), note
    with zipfile.ZipFile(os.path.join(ROOT, "toy-results.zip")) as z:
        assert Image.open(io.BytesIO(z.read("toy-results/02-overlay/map.overlay.figure.png"))).size == (3000, 1500)
    small = R.picture(os.path.join(ROOT, "plain", "again.png"))
    assert not small["reduced"] and small["was"] == small["now"] == (40, 30)
    # above the size limit: smaller previews, and the page says so
    picture("02-overlay/map.overlay.figure.png", size=(2000, 1000))
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT, "--max-mb", "0.001"]) == 0
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    # a limit that no picture fits under: every figure is named where it would stand, none is inside
    assert "would make this page larger than 0.001 MB" in page and embedded(page) == [] and "<img" not in page
    assert "the last 2 figures are not shown; each is named where it would stand" in page
    assert page.count("Not shown: left out to keep this page under its size limit. The file is in the ZIP") == 2
    with contextlib.redirect_stdout(io.StringIO()):
        assert R.main([ROOT]) == 0
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    assert "would make this page larger" not in page and (2000, 1000) in [Image.open(io.BytesIO(b)).size for b in embedded(page)]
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
        # the picture of 9,500 pixels is a figure of an open step and the page has room: up to MAIN_SIDE pixels
        assert sorted(Image.open(io.BytesIO(b)).size for b in embedded(page)) == [(40, 30), (40, 30), (40, 30),
                                                                                  (R.MAIN_SIDE, R.MAIN_SIDE)]
        assert "Shown smaller" not in page and os.path.getsize(os.path.join(root, "review-summary."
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
            ["#step-2", "#step-1", "#step-2", "#step-3", "https://example.org/x"]     # the main figure first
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
            "**Figure 2.2. x.png** `02-odd/tiles/x.png` (in the results folder only, not in the ZIP: in a working folder)" \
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


ADDRESSES = [f"s3://bucket/data/set-{i}/catalog.yaml" for i in range(1, 6)]
SCREENED = "s3://bucket/data/only-screened/catalog.yaml"      # named only in a working step
GRID_CAPTION = ("# Caption\n\n<!-- for the agent: look at every panel before you report this figure -->\n"
                "**One structure in 4 Datasets.** Lines in angle brackets are to be filled in.\n\nPanels:\n" +
                "".join(f"- **P{i}**: `{a}`; centre 1, 2 µm.\n" for i, a in enumerate(ADDRESSES[:4], 1)))


def _grid_files(folder):
    """What a comparison writes: the grid, two previews of it, its panels, the caption, a spec."""
    return [picture(f"{folder}/figure.png", colour=(10, 10, 10)), picture(f"{folder}/figure_preview.png"),
            picture(f"{folder}/figure-preview.jpg"), picture(f"{folder}/out/p1.png"), picture(f"{folder}/out/p2.png"),
            write(f"{folder}/figure.caption.md", GRID_CAPTION),
            write(f"{folder}/panels.yaml", f"panels:\n  - dataset: {ADDRESSES[4]}\n")]


def check_a_session_of_many_figures():
    """What the review of two long sessions asked for: each figure once, a run into the folder of a step is that
    step, the steps in the order of their numbers, working steps folded, the main figures listed under the
    summary, the Datasets after it and read from the files of a step, a script that is not handed over named, and
    no line that was written for the agent."""
    root = os.path.join(TMP, "bench", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        lite = "python3 /opt/tool/cartoagent-lite/cartoagent_lite/platform_panels.py"
        over = lambda n: [picture(f"01-overview/d{n}.overview.png"), write(f"01-overview/d{n}.overview.md", "A.\n")]
        # a log as an earlier session_log wrote it: a run without --step into the folder of a step got a number
        # of its own, and a line is written when a run ends, so the order of the lines is not that of the steps
        SL.append(root, dict(entry(1, "Overviews to find the field", "01-overview", over(1),
                                   script="platform_panels.py", command="overview"),
                             command_line=f"{lite} overview --dataset {ADDRESSES[0]} --step overview", datasets=[]))
        SL.append(root, dict(entry(2, "Working picture of a few genes", "01-overview", over(2),
                                   script="platform_panels.py", command="overview", numbered=False),
                             command_line=f"{lite} overview --dataset {ADDRESSES[1]} --out-dir results/01-overview",
                             datasets=[ADDRESSES[1]]))
        SL.append(root, dict(entry(4, "Working picture of a few genes", "01-overview", over(3),
                                   script="platform_panels.py", command="overview", numbered=False),
                             command_line=f"{lite} overview --dataset {ADDRESSES[2]} --out-dir results/01-overview",
                             datasets=[ADDRESSES[2]]))
        SL.append(root, dict(entry(3, "Hippocampus on 4 technologies", "03-hippocampus", _grid_files("03-hippocampus"),
                                   script="platform_panels.py", command="draw"),
                             command_line=f"{lite} draw --spec s.yaml --step hippocampus", datasets=[]))
        SL.append(root, dict(entry(5, "The same structure in every platform", "03-hippocampus",
                                   _grid_files("03-hippocampus"), script="platform_panels.py", command="draw",
                                   numbered=False),
                             command_line=f"{lite} draw --spec s.yaml --out-dir results/03-hippocampus", datasets=[]))
        # a log as session_log writes it now: the mark of the step, and the same number for the same step again
        SL.append(root, dict(entry(6, "A trial picture", "06-trial", [
            picture("06-trial/t.figure.png"), write("06-trial/t.caption.md", "A trial.\n")], script="overlay.py"),
            role="working"))
        SL.append(root, dict(entry(7, "Cortex on 4 technologies", "07-cortex", [picture("07-cortex/figure.png")],
                                   script="platform_panels.py", command="draw"), role="result"))
        SL.append(root, dict(entry(7, "Cortex on 4 technologies", "07-cortex", [picture("07-cortex/figure.png")],
                                   script="platform_panels.py", command="draw", numbered=False), role="result",
                             again=True))
        # steps made by a script of the agent's own that lies in a working folder
        own = "python3 /sandbox/session/results/work/driver.py"
        SL.append(root, dict(entry(8, "Whole sections", "08-screen", [picture("08-screen/a.jpg"),
                                                                       picture("08-screen/b.jpg")], script="driver.py"),
                             command_line=f"{own} screen --step screen", datasets=[SCREENED]))
        SL.append(root, dict(entry(9, "Islets on 2 technologies", "09-islets", _grid_files("09-islets"),
                                   script="driver.py"), command_line=f"{own} batch --step islets", datasets=[]))
        write("work/driver.py", "print('the driver')\n")
        write(SL.NOTES_NAME, "# Benchmark\n\nThe summary.\n\n## Step 3\nThe verdict on the hippocampus.\n\n"
                             "## Step 5\nSeen again after a second run.\n\n## Step 2\nThe second overview.\n")
        lines = SL.read_log(root)
        merged = R.merge_steps(lines)
        assert [e["step"] for e in merged] == [1, 3, 6, 7, 8, 9], [e["step"] for e in merged]
        assert [e.get("was") for e in R.settle(lines)] == [None, 2, 4, None, 5, None, None, None, None, None]
        assert merged[0]["title"] == "Overviews to find the field" and merged[0]["absorbed"] == [2, 4] and \
            len(merged[0]["runs"]) == 3 and merged[0]["datasets"] == ADDRESSES[1:3]
        assert R.merge_steps(merged) == merged                # merged again: the same
        code, out, err = _report(root, "--name", "bench")
        assert code == 0, err
        page = open(os.path.join(root, "bench-summary.html"), encoding="utf-8").read()
        assert R.page_problems(page) == []
        places = [page.index(f'<section class="step" id="step-{n}">') for n in (1, 3, 6, 7, 8, 9)]
        assert places == sorted(places) and 'id="step-2"' not in page and 'id="step-5"' not in page
        step = {n: page[a:b] for n, a, b in zip((1, 3, 6, 7, 8, 9), places, places[1:] + [len(page)])}
        # the runs into the folder of step 1 are step 1: its title, three runs, their notes; shown folded
        one = step[1]
        assert "<h2>1. Overviews to find the field</h2>" in one and " · 3 runs · " in one
        assert "Working picture of a few genes" not in page and "written again in step" not in page
        assert "<p>The second overview.</p>" in one and "<summary>Commands (3 runs)</summary>" in one
        fold = one[one.index('<details class="working">'):]
        assert "<summary>Working material of this step: 3 pictures, 3 texts</summary>" in fold and \
            fold.count("<img ") == 3 and "<img " not in one[:one.index('<details class="working">')]
        # in a step of several figures the file name tells them apart
        assert 'Figure 1.2. d2.overview.png<span class="path"><code>bench-results/01-overview/' in fold
        # the comparison: the grid once, its previews and panels listed as files; the figure with both notes
        three = step[3]
        assert three.count("<img ") == 1 and 'alt="Figure 3.1: figure.png"' in three
        assert "<p>The verdict on the hippocampus.</p>" in three and "<p>Seen again after a second run.</p>" in three
        assert three.index("The verdict") < three.index("<img ") < three.index("<figcaption>")
        assert "Other forms of the figure above are in the list of files below and are not shown: 2 previews, " \
               "2 single panels." in three, re.findall(r"Other forms[^<]*", three)
        assert "p1.png</code> <span>figure, " in three
        assert '<details class="working">' not in three
        # nothing written for the agent is on the page
        assert "for the agent" not in page and "angle brackets" not in page and "&lt;!--" not in page
        assert "<strong>One structure in 4 Datasets.</strong></p>" in three
        # the mark of the log decides: a figure with a caption that is working material, one without that is a result
        assert '<details class="working">' in step[6] and '<details class="working">' not in step[7]
        assert step[7].count("<img ") == 1 and " · 2 runs · " in step[7]
        # the steps of the agent's own script: pictures without a caption are working material, the grid a result
        assert '<details class="working">' in step[8] and '<details class="working">' not in step[9]
        assert step[9].count("<img ") == 1
        # under the summary: the main figures, then the Datasets (folded: more than three), then the contents
        main = page[page.index('<nav class="main">'):page.index("</nav>")]
        assert re.findall(r'href="#step-(\d)"', main) == ["3", "7", "9"], main
        start = page.index('<details class="datasets">')
        sets = page[start:page.index("</details></details>", start)]
        # from the log, from a command line, and from the caption and the spec of a step with pictures; those of
        # the main figures first, then, folded, one named only in a working step (a screen)
        assert "<summary>Datasets of the main figures (6)</summary>" in sets and \
            all(f"<code>{a}</code>" in sets for a in ADDRESSES + [DATASET]), sets
        assert sets.index("<summary>1 more Dataset named only in other steps (candidates, overviews, screens)"
                          "</summary>") < sets.index(f"<code>{SCREENED}</code>") and \
            max(sets.index(f"<code>{a}</code>") for a in ADDRESSES) < sets.index(f"<code>{SCREENED}</code>")
        assert page.index("<h2>Summary</h2>") < page.index('<nav class="main">') < page.index('class="datasets"') \
            < page.index("<nav><details open>") < places[0]
        nav = page[page.index("<nav><details open>"):places[0]]
        assert nav.count("working material</span>") == 3 and len(re.findall(r'href="#step-\d"', nav)) == 6
        assert len(embedded(page)) + len(re.findall(r'src="data:image/jpeg', page)) == 9      # 3 + 1 + 1 + 1 + 2 + 1
        # the driver is in a working folder, so it is not in the ZIP: said on screen, at the top and at each step
        words = "made by a script that is not in the ZIP: /sandbox/session/results/work/driver.py"
        assert f"warning: steps 8 and 9 were {words}. Save a script of your own" in err, err
        head = page[:page.index("</header>")]
        assert "Steps 8 and 9 were made by a script that is not in the ZIP: <code>/sandbox/session/results/work/" \
               "driver.py</code>" in head
        # said once, at the top: no line at each step it made
        assert "Made by a script that is not" not in page and page.count("made by a script that is not") == 1
        md = open(os.path.join(root, "index.md"), encoding="utf-8").read()
        heads = re.findall(r"(?m)^## (.*)$", md)
        assert heads[:4] == ["Summary", "Main figures", "Datasets", "Contents"] and \
            "- 1. Overviews to find the field (working material)" in md and "for the agent" not in md, heads
        assert "Commands (3 runs):" in md and md.count("![Figure 3.") == 1
        assert md.index("Of the main figures:") < md.index("Named only in other steps") < md.index(SCREENED)
        # the one picture of a step is labelled with the step's title, the path in small text
        assert '<p class="label">Figure 3.1. Hippocampus on 4 technologies<span class="path"><code>bench-results/' \
            "03-hippocampus/03-hippocampus.figure.png</code></span></p>" in step[3], \
            re.findall(r'<p class="label">.*?</p>', step[3])
        # saved inside the results folder, outside work/: in the ZIP, and no warning
        write("scripts/driver.py", "print('the driver')\n")
        code, out, err = _report(root, "--name", "bench")
        assert code == 0 and "not in the ZIP" not in err, err
        page = open(os.path.join(root, "bench-summary.html"), encoding="utf-8").read()
        assert "made by a script that is not" not in page.lower()
        with zipfile.ZipFile(os.path.join(root, "bench-results.zip")) as z:
            assert "bench-results/scripts/driver.py" in z.namelist()
        # a file that says a run is going is never a result
        write(SL.RUNNING_PREFIX + "123.json", "{}")
        assert not any(SL.RUNNING_PREFIX in f["path"] for f in R.plan_zip(root, SL.read_log(root, failed=None))["files"])
        assert R._step_list([4, 5, 6, 9, 11, 12]) == "4 to 6, 9 and 11 and 12" and R._step_list([3]) == "3"
    finally:
        ROOT = saved


def _noise(rel, size, seed):
    import numpy as np
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)
    return rel


def check_the_size_limit_holds():
    """The page ends under --max-mb whatever the figures weigh: result figures stay the largest, working pictures
    are made small first and then only named, and the top of the page says what was done."""
    root = os.path.join(TMP, "heavy", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        for n in (1, 3):                                   # two steps of working pictures, two result figures
            SL.append(root, dict(entry(n, f"Overviews {n}", f"0{n}-over", [
                _noise(f"0{n}-over/w{k}.png", (500, 350), 10 * n + k) for k in range(4)]), role="working"))
            SL.append(root, entry(n + 1, f"Grid {n + 1}", f"0{n + 1}-grid", [
                _noise(f"0{n + 1}-grid/figure.png", (800, 600), n), write(f"0{n + 1}-grid/figure.caption.md", "G.\n")]))

        def built(max_mb):
            info = {}
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                R.build(root, name="heavy", max_mb=max_mb, with_zip=False, report=info)
            path = os.path.join(root, "heavy-summary.html")
            page = open(path, encoding="utf-8").read()
            sides = {}
            for alt, kind, data in re.findall(r'<img alt="Figure ([\d.]+): [^"]*" src="data:image/(\w+);base64,'
                                              r'([A-Za-z0-9+/=]+)"', page):
                sides[alt] = max(Image.open(io.BytesIO(base64.b64decode(data))).size)
            return page, os.path.getsize(path), info, sides

        page, size, info, sides = built(40)                 # room for all: every picture whole, no note
        assert info["size"] is None and len(sides) == 10 and "shown smaller" not in page
        assert sides["2.1"] == 800 and sides["1.1"] == 500
        whole = size
        seen = set()
        for share in (0.6, 0.3, 0.12, 0.03, 0.004):         # ever less room
            max_mb = whole * share / 1024 / 1024
            page, size, info, sides = built(max_mb)
            assert size <= max_mb * 1024 * 1024, (share, size, info["size"])
            assert R.page_problems(page) == []
            how = info["size"]
            assert how and how["results"] == 2 and how["working"] == 8
            results = [v for k, v in sides.items() if k in ("2.1", "4.1")]
            working = [v for k, v in sides.items() if k not in ("2.1", "4.1")]
            # result figures are never smaller than working pictures, and go last
            assert not working or (len(results) == 2 and min(results) >= max(working)), (share, sides)
            assert not how["dropped"] or not working
            assert (len(working) == 8) == bool(how["working_side"]) and len(working) in (0, 8)
            head = page[:page.index("</header>")]
            assert f"would make this page larger than {max_mb:g} MB" in head and page.count("shown smaller than") == 1
            if not how["working_side"]:
                assert "The 8 working pictures (of working steps, and beside a figure, such as where its fields lie) "\
                       "are not shown: each step names its pictures in its list of files." \
                    in head and "4 pictures of this step are not shown, to keep this page under" in page, (head[-900:], re.findall(r"pictures? of this step[^<]*", page))
                assert "w0.png</code> <span>figure, " in page          # still named with its path
            if how["dropped"]:
                assert f"the last {len(how['dropped'])} figure" in head and \
                    "Not shown: left out to keep this page under its size limit." in page
                # the room that the figure taken off leaves goes to the one that stays
            assert info["figures"] == len(sides) and info["not_shown"] == 10 - len(sides)
            seen.add((how["result_side"], how["working_side"], len(how["dropped"])))
        assert len(seen) >= 3, seen                          # the levels were really used
        assert any(d for _, _, d in seen) and any(w for _, w, _ in seen)
        # a figure taken off leaves room: it goes to the figure that stays, which is then larger than the last level
        two = ["02-grid/figure.png", "04-grid/figure.png"]
        last = len(R.picture(os.path.join(root, two[0]), R.SIZE_LEVELS[-1][0], 600_000)["uri"])
        made, how = R.pictures_for_page(root, [{"path": x} for x in two], (1.7 * last + R.PAGE_MARGIN) / 1024 / 1024)
        assert how["dropped"] == two[1:] and made[two[1]]["uri"] is None and R._uri_bytes(made) <= 1.7 * last
        assert max(made[two[0]]["now"]) > R.SIZE_LEVELS[-1][0] and how["result_side"] == max(made[two[0]]["now"]) \
            and len(made[two[0]]["uri"]) > 1.2 * last, (made[two[0]]["now"], how)
        # without a mark on any step, every figure counts as a result figure
        made, how = R.pictures_for_page(root, [{"path": "02-grid/figure.png"}, {"path": "01-over/w0.png"}], 0.5)
        assert how["working"] == 0 and how["results"] == 2
    finally:
        ROOT = saved


def check_a_step_without_a_mark_keeps_its_size():
    """The figures of a step without a mark (a map of a lite script, no caption) are shown open on the page, so
    they are main figures for the size rule too: never named as working pictures, never taken off before the
    working pictures. Only the pictures of a working step go first."""
    root = os.path.join(TMP, "unmarked", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        SL.append(root, entry(1, "Gene maps", "01-maps", [_noise(f"01-maps/m{k}.png", (500, 350), k) for k in range(3)],
                              script="maps.py", command="genes"))
        SL.append(root, dict(entry(2, "Trial pictures", "02-trial", [
            _noise(f"02-trial/t{k}.png", (500, 350), 20 + k) for k in range(4)], script="overlay.py"),
            role="working"))
        SL.append(root, entry(3, "Grid", "03-grid", [_noise("03-grid/figure.png", (800, 600), 9),
                                                     write("03-grid/figure.caption.md", "G.\n")]))
        info = {}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            R.build(root, name="whole", max_mb=40, with_zip=False, report=info)
        whole = os.path.getsize(os.path.join(root, "whole-summary.html"))
        max_mb = whole * 0.55 / 1024 / 1024
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            R.build(root, name="whole", max_mb=max_mb, with_zip=False, report=info)
        path = os.path.join(root, "whole-summary.html")
        page = open(path, encoding="utf-8").read()
        assert os.path.getsize(path) <= max_mb * 1024 * 1024
        how = info["size"]
        assert how and how["results"] == 4 and how["working"] == 4, how
        head = page[:page.index("</header>")]
        assert "The 4 main figures are shown at up to" in head and "The 4 working pictures" in head, head
        one = page[page.index('id="step-1"'):page.index('id="step-2"')]
        two = page[page.index('id="step-2"'):page.index('id="step-3"')]
        assert '<details class="working">' not in one and one.count("<img ") == 3, one[:2000]
        assert "of this step are not shown, to keep this page" not in one
        assert two.count("<img ") == 0 or how["working_side"], two[:2000]
        assert info["main"] == [3] and info["working"] == [2]
    finally:
        ROOT = saved


def check_a_figure_too_large_is_shown_as_its_preview():
    """A main figure above the cap of pixels is never left off the page while a smaller form of it exists: its
    preview is shown in its place, with one line that says where the full picture is and how large it is. Without
    such a form the page names the figure as before. The cap is lowered here, so no large file is written."""
    root = os.path.join(TMP, "standin", "results")
    global ROOT
    saved, ROOT = ROOT, root
    cap, R.PIXELS_CAP = R.PIXELS_CAP, 10_000
    try:
        SL.append(root, entry(1, "Grid on 3 technologies", "01-grid", [
            _noise("01-grid/figure.png", (300, 200), 1), _noise("01-grid/figure_preview.png", (90, 60), 2),
            _noise("01-grid/out/p1.png", (60, 60), 3), write("01-grid/figure.caption.md", "The grid.\n")]))
        SL.append(root, entry(2, "A map", "02-map", [_noise("02-map/m.figure.png", (200, 150), 4),
                                                     _noise("02-map/m.png", (80, 60), 5)], script="maps.py"))
        assert R.picture(os.path.join(root, "01-grid", "figure.png"), pixels_cap=10 ** 6)["uri"]
        assert R.picture(os.path.join(root, "01-grid", "figure.png"))["uri"] is None
        code, out, err = _report(root, "--name", "s")
        assert code == 0, err
        page = open(os.path.join(root, "s-summary.html"), encoding="utf-8").read()
        one = page[page.index('id="step-1"'):page.index('id="step-2"')]
        two = page[page.index('id="step-2"'):]
        assert [Image.open(io.BytesIO(b)).size for b in embedded(page)] == [(90, 60), (80, 60)]
        assert "Not shown" not in page and "is not shown on this page" not in page
        assert one.count("Shown here: its preview (<code>s-results/01-grid/figure_preview.png</code>, 90 × 60 pixels). "
                         "The full picture, 300 × 200 pixels, is too large to put into this page; it is in the ZIP "
                         "at the path above.") == 1, one
        # the label and the path are those of the figure; the preview is no longer counted as not shown
        assert "Figure 1.1. Grid on 3 technologies" in one and \
            '<span class="path"><code>s-results/01-grid/figure.png</code></span>' in one
        assert "are not shown: 1 single panel." in one and "preview" not in one.split("Other forms")[1].split("</p>")[0]
        assert "Shown here: the picture without its frame (<code>s-results/02-map/m.png</code>, 80 × 60 pixels). The "\
               "full picture, 200 × 150 pixels, is too large" in two and "Other forms" not in two
        assert "note: 2 figures are too large to put into the page" in out and \
            "the page shows a preview or the picture without its frame in their place" in out, out
        assert "too large to show on the page" not in out and R.page_problems(page) == []
        # the page alone (no ZIP): the full picture is the file at the path
        info = {}
        with contextlib.redirect_stdout(io.StringIO()):
            R.build(root, name="s", with_zip=False, report=info)
        page = open(os.path.join(root, "s-summary.html"), encoding="utf-8").read()
        assert info["stand_ins"] == 2 and info["not_shown"] == 0 and info["shown"]["01-grid/figure.png"] == (90, 60)
        assert "(<code>01-grid/figure_preview.png</code>, 90 × 60 pixels). The full picture, 300 × 200 pixels, is too " \
               "large to put into this page; it is the file at the path above." in page
        # of two forms that can be read, the larger one stands in; one above the cap cannot
        _noise("01-grid/figure-preview.jpg", (120, 80), 6)
        SL.append(root, dict(entry(1, "Grid on 3 technologies", "01-grid", ["01-grid/figure-preview.jpg"]),
                             numbered=False, again=True))
        made, _ = R.pictures_for_page(root, [{"path": "01-grid/figure.png", "forms": [
            ({"path": "01-grid/figure_preview.png"}, "a preview"), ({"path": "01-grid/figure-preview.jpg"}, "a preview"),
            ({"path": "02-map/m.figure.png"}, "a preview"), ({"path": "01-grid/gone.png"}, "a preview")]}])
        assert made["01-grid/figure.png"]["stand"]["file"]["path"] == "01-grid/figure-preview.jpg" and \
            made["01-grid/figure.png"]["stand"]["full"] == (300, 200)
        # no other form: the line of before; the printed note names the form that is shown for the other figure
        for name in ("figure_preview.png", "figure-preview.jpg"):
            os.remove(os.path.join(root, "01-grid", name))
        code, out, err = _report(root, "--name", "s")
        page = open(os.path.join(root, "s-summary.html"), encoding="utf-8").read()
        assert "the page shows the picture without its frame in its place" in out and "preview in" not in out, out
        assert "Not shown: the picture is 300 × 200 pixels, above the 0.01 million pixels this page can make " \
               "smaller. The file is in the ZIP at the path above." in page
        assert "1 figure is not shown on this page" in page and "note: 1 figure is too large to show on the page" in out
        assert "note: 1 figure is too large to put into the page" in out
        # a preview that is itself made smaller for the page: the line gives its own size and the size shown
        _noise("03-wide/figure.png", (1100, 1000), 7)
        _noise("03-wide/figure_preview.png", (1000, 900), 8)
        R.PIXELS_CAP = 1_000_000
        usual = len(R.picture(os.path.join(root, "03-wide", "figure_preview.png"))["uri"])
        made, how = R.pictures_for_page(root, [{"path": "03-wide/figure.png", "forms": [
            ({"path": "03-wide/figure_preview.png"}, "a preview")]}], (0.8 * usual + R.PAGE_MARGIN) / 1024 / 1024)
        pm = made["03-wide/figure.png"]
        assert how and pm["uri"] and pm["was"] == (1000, 900) and 700 <= pm["now"][0] < 1000, (how, pm["now"])
        words = R._stand_words(pm, None, False, {"path": "03-wide/figure.png"})
        assert f"<code>03-wide/figure_preview.png</code>, 1,000 × 900 pixels, made smaller for this page: " \
               f"{pm['now'][0]:,} × {pm['now'][1]:,} pixels). The full picture, 1,100 × 1,000 pixels, is too large" \
            in words, words
        R.PIXELS_CAP = 10_000
        _noise("01-grid/figure_preview.png", (90, 60), 2)
        os.remove(os.path.join(root, "02-map", "m.png"))
        code, out, err = _report(root, "--name", "s", "--no-zip")
        assert "note: 1 figure is too large to put into the page" in out and \
            "the page shows its preview in its place" in out, out
    finally:
        ROOT, R.PIXELS_CAP = saved, cap


def check_the_page_uses_its_room():
    """Main figures are as large as the limit of the page allows, up to their own size; working pictures come
    after; the limit always holds."""
    root = os.path.join(TMP, "room", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        fig, work = _noise("01-grid/figure.png", (2600, 1900), 1), _noise("02-over/w.png", (2400, 500), 2)
        SL.append(root, entry(1, "Grid", "01-grid", [fig, write("01-grid/figure.caption.md", "G.\n")]))
        SL.append(root, dict(entry(2, "Overview", "02-over", [work]), role="working"))
        figures = [{"path": fig}, {"path": work}]
        usual = {p: R.picture(os.path.join(root, p)) for p in (fig, work)}
        assert usual[fig]["now"] == (2000, 1462) and usual[work]["now"] == (2000, 417)
        base = sum(len(v["uri"]) for v in usual.values())

        def made_with(room):                              # `room` characters of pictures fit into the page
            made, how = R.pictures_for_page(root, figures, (room + R.PAGE_MARGIN) / 1024 / 1024, {fig})
            assert R._uri_bytes(made) <= room
            return made, how
        # no more room than the usual sizes need: as before
        made, how = made_with(base)
        assert how is None and made[fig]["now"] == (2000, 1462) and made[work]["now"] == (2000, 417)
        # some more room: the main figure takes it, and the working picture stays at its usual size
        made, how = made_with(base + len(usual[fig]["uri"]) // 2)
        assert how is None and 2000 < made[fig]["now"][0] < 2600 and made[fig]["reduced"], made[fig]["now"]
        assert made[work]["now"] == (2000, 417)
        assert len(made[fig]["uri"]) > 1.3 * len(usual[fig]["uri"]), "the room is used"
        again, _ = made_with(base + len(usual[fig]["uri"]) // 2)
        assert again[fig]["uri"] == made[fig]["uri"], "a second run gives the same page"
        # room for the file itself: the main figure whole; a working picture never above the usual side
        whole = R._uri_len(os.path.getsize(os.path.join(root, fig)), "png")
        made, how = made_with(whole + len(usual[work]["uri"]) + 10)
        assert how is None and made[fig]["now"] == (2600, 1900) and not made[fig]["reduced"]
        assert base64.b64decode(made[fig]["uri"].split(",", 1)[1]) == open(os.path.join(root, fig), "rb").read()
        assert made[work]["now"] == (2000, 417)
        # less room than the usual sizes: a level of sizes first, and what is left of the room is used after it
        made, how = made_with(int(base * 0.7))
        assert how and how["working_side"] and max(made[work]["now"]) <= 900 < max(made[fig]["now"]) <= 2600
        assert how["result_side"] == max(made[fig]["now"]) and R._uri_bytes(made) > 0.6 * base * 0.7
        # a main figure is shown at up to MAIN_SIDE pixels even when its file is small
        side, R.MAIN_SIDE = R.MAIN_SIDE, 1000
        try:
            flat = picture("03-flat/figure.png", size=(3000, 2400))
            made, _ = R.pictures_for_page(root, [{"path": flat}], 20)
            assert made[flat]["now"] == (2000, 1600), "never below the usual size"
            R.MAIN_SIDE = 2500
            made, _ = R.pictures_for_page(root, [{"path": flat}], 20)
            assert made[flat]["now"] == (2500, 2000)
            # a figure just above MAIN_SIDE whose file is smaller than the picture made at MAIN_SIDE pixels: the
            # file itself goes in, not a larger picture that shows less; one with far more pixels is still reduced
            from PIL import ImageDraw
            for name, size in (("03-flat/lines.png", (2600, 1200)), ("03-flat/tall.png", (2600, 2600))):
                im = Image.new("RGB", size, "white")
                d = ImageDraw.Draw(im)
                for x in range(0, size[0], 7):
                    d.line([(x, 0), (x + 300, size[1])], fill=(x % 200, 30, 90))
                im.save(os.path.join(root, name))
            lines, tall = "03-flat/lines.png", "03-flat/tall.png"
            file_bytes = os.path.getsize(os.path.join(root, lines))
            at_top = R._Decoded(os.path.join(root, lines)).at(2500)
            assert file_bytes < at_top["bytes"], (file_bytes, at_top["bytes"])
            made, _ = R.pictures_for_page(root, [{"path": lines}, {"path": tall}], 20)
            assert made[lines]["now"] == (2600, 1200) and not made[lines]["reduced"] and \
                made[lines]["bytes"] == file_bytes, made[lines]["now"]
            assert made[tall]["now"] == (2500, 2500) and made[tall]["reduced"], made[tall]["now"]
        finally:
            R.MAIN_SIDE = side
        # the whole page: close to the limit, never above it
        info = {}
        max_mb = (base + len(usual[fig]["uri"]) // 2) / 1024 / 1024
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            R.build(root, name="room", max_mb=max_mb, with_zip=False, report=info)
        size = os.path.getsize(os.path.join(root, "room-summary.html"))
        assert 0.8 * max_mb * 1024 * 1024 < size <= max_mb * 1024 * 1024, (size, max_mb)
        assert info["shown"][fig][0] > 2000
        # a main figure wider than the text may use the width of the window; a working picture stays in the text
        page = open(os.path.join(root, "room-summary.html"), encoding="utf-8").read()
        assert page.count(' class="wide">') == 1 and 'figure.png" src="data:image/' in page and \
            "figure img.wide { max-width: calc(100vw - 2.4rem);" in page and R.page_problems(page) == []
    finally:
        ROOT = saved


def check_the_compact_zip():
    """--compact: a small ZIP beside the full one, without the single panels and the large files, a preview always
    in; its list of files names what was left out with the size, and its page says where such a file is."""
    root = os.path.join(TMP, "compact", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        SL.append(root, entry(1, "Grid on 3 technologies", "01-grid", [
            _noise("01-grid/figure.png", (700, 600), 1), _noise("01-grid/figure_preview.png", (700, 500), 2),
            _noise("01-grid/out/p1.png", (50, 50), 3), write("01-grid/out/p1.json", "{}\n"),
            write("01-grid/figure.caption.md", "The grid.\n"), write("01-grid/settings.json", "{}\n"),
            write("01-grid/figure.spec.yaml", "tissue: toy\n"), write("01-grid/coverage.tsv", "panel\tgene\na\tG\n")]))
        SL.append(root, dict(entry(2, "Overviews", "02-over", [
            _noise("02-over/small.png", (60, 40), 4), _noise("02-over/large.png", (700, 600), 5),
            write("02-over/long.tsv", "x\n" + "0123456789\n" * 150_000)]), role="working"))
        write(SL.NOTES_NAME, "The answer.\n\n## Step 1\nThe grid.\n")
        sizes = {n: os.path.getsize(os.path.join(root, n)) for n in
                 ("01-grid/figure.png", "01-grid/figure_preview.png", "02-over/large.png", "02-over/long.tsv")}
        assert all(v > 1024 * 1024 for v in sizes.values()), sizes
        code, out, err = _report(root, "--name", "c", "--compact", "--compact-mb", "1")
        assert code == 0 and err == "", err
        small_zip = os.path.join(root, "c-compact.zip")
        assert f"\ncompact results: {small_zip} (" in out and "4 files of the full ZIP (" in out and \
            "Give this one when the results are to be shared or hosted." in out, out
        with zipfile.ZipFile(small_zip) as z:
            names = z.namelist()
            assert z.testzip() is None and z.comment == R.MARK.encode("ascii")
            page = z.read("c-compact/c-summary.html").decode("utf-8")
            manifest = [r.split("\t") for r in z.read("c-compact/MANIFEST.tsv").decode("utf-8").splitlines()]
            md = z.read("c-compact/index.md").decode("utf-8")
        assert names[:5] == [f"c-compact/{n}" for n in ("c-summary.html", "index.md", SL.LOG_NAME, SL.NOTES_NAME,
                                                        "MANIFEST.tsv")], names[:5]
        assert sorted(names[5:]) == [f"c-compact/{n}" for n in (
            "01-grid/coverage.tsv", "01-grid/figure.caption.md", "01-grid/figure.spec.yaml",
            "01-grid/figure_preview.png", "01-grid/out/p1.json", "01-grid/settings.json", "02-over/small.png")], names
        # the list of files: what is inside, then what was left out, with its size and where it is
        left = {r[5]: (int(r[1]), r[6]) for r in manifest[1:] if r[4] == "no"}
        assert left == {
            "01-grid/figure.png": (sizes["01-grid/figure.png"], "left out: the full-size figure; its preview "
                                   "figure_preview.png is inside; it is in c-results.zip, at "
                                   "c-results/01-grid/figure.png"),
            "01-grid/out/p1.png": (os.path.getsize(os.path.join(root, "01-grid/out/p1.png")),
                                   "left out: a single panel of a figure; it is in c-results.zip, at "
                                   "c-results/01-grid/out/p1.png"),
            "02-over/large.png": (sizes["02-over/large.png"], "left out: larger than 1 MB; it is in c-results.zip, "
                                  "at c-results/02-over/large.png"),
            # a table above the size is left out like any other file
            "02-over/long.tsv": (sizes["02-over/long.tsv"], "left out: larger than 1 MB; it is in c-results.zip, "
                                 "at c-results/02-over/long.tsv"),
        }, left
        assert sorted(r[0] for r in manifest[1:] if r[4] == "yes") == sorted(n for n in names
                                                                             if not n.endswith("MANIFEST.tsv"))
        # its page: the same pictures, the paths of the compact ZIP, and where a file is that is not inside
        full_page = open(os.path.join(root, "c-summary.html"), encoding="utf-8").read()
        assert page != full_page and embedded(page) == embedded(full_page) and R.page_problems(page) == []
        head = page[:page.index("</header>")]
        assert "It is the page of the compact ZIP <code>c-compact.zip</code>" in head and \
            "is in the full ZIP <code>c-results.zip</code>, at the path shown, below its top folder." in head
        assert "4 files (" in head and "are not in this compact ZIP: the single panels of a figure, and files above " \
            "1 MB" in head and "They are in the full ZIP <code>c-results.zip</code>." in head, head[-900:]
        assert '<code>01-grid/figure.png</code> <span class="out">(not in this compact ZIP: the full-size ' \
               "figure; its preview figure_preview.png is inside; it is in c-results.zip)</span>" in page
        assert "not in this compact ZIP: larger than 1 MB; it is in c-results.zip" in page
        assert "c-results/" not in page and "in the results folder only" not in page
        for path in re.findall(r"<code>(c-compact/[^<]+?[^/])</code>(?! <span class=\"out\">)", page):
            assert path in names or "; not in this compact ZIP: " in page.split(f"<code>{path}</code> <span>")[1] \
                .split("</span>")[0], path
        shown = re.findall(r"!\[[^\]]*\]\(<([^>]+)>\)", md)
        assert shown == ["02-over/small.png"] and "(not in this compact ZIP: the full-size figure" in md, shown
        # file names that get their folder's name in front (a name used in two folders): the list of the compact
        # ZIP gives a file that was left out by its path inside the full ZIP, and a preview by its name inside
        plan = R.plan_zip(root, SL.read_log(root, failed=None), own=("c-summary.html", "index.md", "MANIFEST.tsv"))
        twice = dict(plan, files=[dict(f, zip=f["path"].replace("/", "/" + f["path"].split("/")[0] + ".", 1)
                                       if f["path"].startswith("01-grid/") and f["path"].count("/") == 1 else f["zip"])
                                  for f in plan["files"]])
        twice["names"] = {f["path"]: f["zip"] for f in twice["files"]}
        lean = R.plan_compact(twice, "c-results.zip", 1, "c-results")
        rows = [r.split("\t") for r in R.manifest_text("c-compact", lean, []).splitlines()]
        row = [r for r in rows if r[5] == "01-grid/figure.png"][0]
        assert row[0] == "" and row[4] == "no" and row[6] == (
            "left out: the full-size figure; its preview 01-grid.figure_preview.png is inside; it is in "
            "c-results.zip, at c-results/01-grid/01-grid.figure.png"), row
        assert ["c-compact/01-grid/01-grid.figure_preview.png", "yes"] in [[r[0], r[4]] for r in rows]
        assert R.plan_compact(plan, "c-results.zip")["compact"]["full_top"] == "c-results"
        # the full ZIP is as without --compact: every file, its own page, and no ZIP inside a ZIP
        with zipfile.ZipFile(os.path.join(root, "c-results.zip")) as z:
            full = z.namelist()
            assert z.read("c-results/c-summary.html").decode("utf-8") == full_page
        assert len(full) == 5 + 11 and "c-results/01-grid/figure.png" in full and "compact" not in full_page
        size = os.path.getsize(small_zip)
        assert size < os.path.getsize(os.path.join(root, "c-results.zip")) - 2_000_000, size
        # written again: the compact ZIP of before is in neither ZIP; the default size keeps files up to 1.5 MB
        code, out, err = _report(root, "--name", "c", "--compact")
        assert code == 0 and R.COMPACT_MB == 1.5
        for name in ("c-results.zip", "c-compact.zip"):
            with zipfile.ZipFile(os.path.join(root, name)) as z:
                assert not any(n.endswith(".zip") for n in z.namelist()), z.namelist()
        with zipfile.ZipFile(small_zip) as z:
            inside = z.namelist()
        assert "c-compact/02-over/large.png" in inside and "c-compact/01-grid/figure.png" in inside and \
            "c-compact/01-grid/out/p1.png" not in inside
        # without --compact the compact ZIP of an earlier run is removed (it would hold an older page)
        with_compact = open(os.path.join(root, "c-summary.html"), encoding="utf-8").read()
        code, out, err = _report(root, "--name", "c")
        assert code == 0 and not os.path.exists(small_zip) and "compact results" not in out
        # the page is the same with and without --compact, also when the limit of the page decides the sizes: the
        # room for the pictures is that of the longer page in both runs
        assert open(os.path.join(root, "c-summary.html"), encoding="utf-8").read() == with_compact
        pages = []
        for more in ((), ("--compact",)):
            code, out, err = _report(root, "--name", "c", "--max-mb", "1.2", *more)
            assert code == 0 and "would make the page larger than 1.2 MB" in out, out + err
            pages.append(open(os.path.join(root, "c-summary.html"), encoding="utf-8").read())
        with zipfile.ZipFile(small_zip) as z:
            lean_page = z.read("c-compact/c-summary.html")
        assert pages[0] == pages[1] and len(pages[1].encode("utf-8")) <= 1.2 * 1024 * 1024 >= len(lean_page)
        code, out, err = _report(root, "--name", "c")
        # --compact with --no-zip: one sentence; a file of that name that is not ours is never overwritten
        code, out, err = _report(root, "--name", "c", "--compact", "--no-zip")
        assert code == 2 and err.startswith("error: The compact ZIP is written beside the full ZIP") and \
            err.count("\n") == 1, err
        write("c-compact.zip", "mine\n")
        code, out, err = _report(root, "--name", "c", "--compact")
        assert code == 2 and "already holds c-compact.zip, which report.py did not write" in err, err
        assert open(small_zip).read() == "mine\n"
    finally:
        ROOT = saved


PANELS_TOOL = '''import argparse, os, sys
sys.path.insert(0, {repo!r})
from PIL import Image
from cartoagent_lite import platform_panels as P, session_log

A, B = "s3://toy-bucket/data/a/catalog.yaml", "s3://toy-bucket/data/b/catalog.yaml"


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "overview"):
        sub.add_parser(c).add_argument("--out-dir", required=True)
    a = p.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    def put(name, text=None, side=None):
        path = os.path.join(a.out_dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if text is not None:
            open(path, "w", encoding="utf-8").write(text)
        else:
            import numpy as np
            rng = np.random.default_rng(len(name))
            Image.fromarray(rng.integers(0, 255, (side, side, 3), dtype=np.uint8)).save(path)
    if a.cmd == "draw":
        put("figure.png", side=700)
        put("figure_preview.png", side=200)
        put("out/p1.png", side=200)
        put("field_locations.png", side=600)
        put("figure.caption.md", "**Islets on 2 technologies.** What the reader needs.\\n\\n## Settings\\n\\n"
                                 "- INS: #ff0000, radius 1 µm\\n")
        put("field_locations.caption.md", "Where the fields lie.\\n")
        P.tell_log([A, B], "Islets on 2 technologies")
    else:
        put("overview.png", side=300)
        P.tell_log([A], "Overview: a (INS)")
    return 0


sys.exit(session_log.run(main, P.TITLES, role=P.STEP_ROLES))
'''


def check_the_panel_script_and_the_page():
    """platform_panels.py and the session log agree: the Datasets and the title the script tells the log are
    kept, a draw step is a result and an overview working material, and on the page only the grid of a draw step
    is a result figure (where the fields lie is a working picture) and the settings of its caption are folded."""
    work = os.path.join(TMP, "joined")
    os.makedirs(work)
    tool = os.path.join(work, "platform_panels.py")
    with open(tool, "w", encoding="utf-8") as fh:
        fh.write(PANELS_TOOL.format(repo=REPO_ROOT))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg")
    for argv in (["overview", "--out-dir", "results", "--step", "overview"],
                 ["draw", "--out-dir", "results", "--step", "islets"]):
        r = subprocess.run([sys.executable, tool, *argv], capture_output=True, text=True, env=env, cwd=work)
        assert r.returncode == 0, r.stderr
    root = os.path.join(work, "results")
    over, draw = SL.read_log(root)
    assert over["role"] == "working" and over["title"] == "Overview: a (INS)" and \
        over["datasets"] == ["s3://toy-bucket/data/a/catalog.yaml"], over
    assert draw["role"] == "result" and draw["title"] == "Islets on 2 technologies" and \
        draw["datasets"] == ["s3://toy-bucket/data/a/catalog.yaml", "s3://toy-bucket/data/b/catalog.yaml"], draw
    info = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        R.build(root, name="joined", max_mb=40, with_zip=False, report=info)
    page = open(os.path.join(root, "joined-summary.html"), encoding="utf-8").read()
    assert R.page_problems(page) == [] and info["main"] == [2] and info["working"] == [1]
    step = page[page.index('id="step-2"'):]
    cap = next(c for c in re.findall(r"<figcaption>.*?</figcaption>", step, re.S) if "reader needs" in c)
    assert "<strong>Islets on 2 technologies.</strong>" in cap and "<details><summary>Settings</summary>" in cap \
        and cap.index("What the reader needs") < cap.index("<summary>Settings") < cap.index("#ff0000"), cap
    assert 'alt="Figure 2.1: figure.png"' in step and 'alt="Figure 2.2: field_locations.png"' in step, \
        re.findall(r'alt="[^"]*"', step)
    # the grid is labelled with the step's title, the picture beside it with its file name
    labels = re.findall(r'<p class="label">(Figure 2\.\d\. [^<]*)<span class="path">', step)
    assert labels == ["Figure 2.1. Islets on 2 technologies", "Figure 2.2. field_locations.png"], labels
    md = open(os.path.join(root, "index.md"), encoding="utf-8").read()
    assert "**Figure 2.1. Islets on 2 technologies** `02-islets/figure.png`" in md and \
        "**Figure 2.2. field\\_locations.png**" in md, re.findall(r"\*\*Figure 2[^\n]*", md)
    # with little room: the grid is the one result figure; where the fields lie goes with the working pictures
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        R.build(root, name="joined", max_mb=0.9, with_zip=False, report=info)
    assert info["size"] and info["size"]["results"] == 1 and info["size"]["working"] == 2, info["size"]
    assert R._is_whole_figure("figure.png") and R._is_whole_figure("a.figure.png") and \
        not R._is_whole_figure("field_locations.png") and not R._is_whole_figure("figure_preview.png")
    assert R.caption_html("Plain.\n") == "<p>Plain.</p>"


RULES_NOTES = """# Kidney on three technologies

One figure of the kidney (step 2).

## Rules applied
- Normal samples only (the user's request): left out 12 Datasets.
- At least 3 technologies (a default; state another number to change it): left out 0 Datasets.

## Step 2
The figure.

## Not verified
- The names are drafts.
"""
RULES_TSV = ("rule\tvalue\tsource\tdatasets_left_out\n"
             "normal samples only\tyes\tthe user's request\t12\n"
             "technologies at least\t3\tdefault\t0\n"
             "a rule with <b> and | in it\t*x*\tdefault\t1\n")


def check_rules_applied():
    """The section "Rules applied" of the notes is a block of its own under the summary and above the main
    figures, on the page and in index.md, and not at the end of the page. Without the section, after a survey or
    a panel figure, one line says that it is missing and what belongs in it, and the page is written; a step's
    rules_applied.tsv is then shown in the block."""
    global ROOT
    saved = ROOT

    def session(name, survey=True, table=False, notes=None):
        global ROOT
        ROOT = os.path.join(TMP, name, "results")
        files = [write("01-survey/tissues.tsv", "tissue\tn\nkidney\t3\n")]
        if table:
            files.append(write("01-survey/rules_applied.tsv", RULES_TSV))
        SL.append(ROOT, entry(1, "Survey of the catalog", "01-survey", files,
                              script="catalog_survey.py" if survey else "datasets.py"))
        SL.append(ROOT, entry(2, "Kidney on 3 technologies", "02-kidney", [
            picture("02-kidney/figure.png"), write("02-kidney/figure.caption.md", "The kidney.\n")],
            script="platform_panels.py" if survey else "overlay.py", command="draw" if survey else None))
        if notes:
            write(SL.NOTES_NAME, notes)
        code, out, err = _report(ROOT, "--name", name)
        assert code == 0 and err == "", (code, err)
        page = open(os.path.join(ROOT, f"{name}-summary.html"), encoding="utf-8").read()
        assert R.page_problems(page) == []
        return out, page, open(os.path.join(ROOT, "index.md"), encoding="utf-8").read()

    try:
        # 1. the section of the notes: its own block, under the summary, above the main figures
        out, page, md = session("rules-notes", notes=RULES_NOTES)
        assert "Rules applied" not in out, out
        heads = re.findall(r"<h2>(.*?)</h2>", page)
        assert heads == ["Summary", "Rules applied", "1. Survey of the catalog", "2. Kidney on 3 technologies",
                         "Not verified"], heads
        assert page.index("<h2>Summary</h2>") < page.index('<section class="rules">') < \
            page.index('<nav class="main">') < page.index("<nav>")
        block = page[page.index('<section class="rules">'):page.index('<nav class="main">')]
        assert "<li>Normal samples only (the user's request): left out 12 Datasets.</li>" in block and \
            "(a default; state another number to change it)" in block, block
        assert page.count("Normal samples only") == 1 and 'href="#more-1">Not verified' in page
        assert md.index("\n## Summary\n") < md.index("\n## Rules applied\n") < md.index("\n## Main figures\n")
        assert md.count("## Rules applied") == 1 and "- Normal samples only (the user's request)" in md
        with zipfile.ZipFile(os.path.join(ROOT, "rules-notes-results.zip")) as z:
            inside = z.read("rules-notes-results/index.md").decode("utf-8")
        assert inside.index("\n## Summary\n") < inside.index("\n## Rules applied\n") < inside.index("\n## Main figures\n")
        notes = R.read_notes(os.path.join(ROOT, SL.NOTES_NAME))
        assert notes["rules"].startswith("- Normal samples only") and [h for h, _ in notes["more"]] == ["Not verified"]
        assert R.read_notes(os.path.join(saved, SL.NOTES_NAME))["rules"] == ""       # notes without it: as before

        # 2. no section after a survey: one line says so and what belongs there; the page is written
        out, page, md = session("rules-none", notes="Summary.\n\n## Step 2\nThe figure.\n")
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and line[0].startswith("note: ") and "has no '## Rules applied' section" in line[0] \
            and "catalog_survey.py and platform_panels.py" in line[0] and "where it came from (the user's request, " \
            "a default, or always kept)" in line[0] and "how many Datasets it left out" in line[0] and "Until then" not in line[0], out
        assert "Rules applied" not in page and "Rules applied" not in md and '<nav class="main">' in page

        # 3. no section, and the survey's own table is in its step folder: the block shows that table
        out, page, md = session("rules-table", table=True, notes="Summary.\n")
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and line[0].endswith("Until then the page shows the table 01-survey/rules_applied.tsv "
                                                   "of step 1 in its place."), out
        assert page.index("<h2>Summary</h2>") < page.index('<section class="rules">') < page.index('<nav class="main">')
        block = page[page.index('<section class="rules">'):page.index('<nav class="main">')]
        assert "The notes hold no list of the rules. This is the table that step 1 wrote itself " \
               "(<code>rules-table-results/01-survey/rules_applied.tsv</code>)." in block, block
        # the table says where a value was set, not who stated the rule: the page says so beside it
        assert R.RULES_TABLE_NOTE in block and R.RULES_TABLE_NOTE in md and \
            "A rule that the user stated with the value of a default reads as a default in it." == \
            R.RULES_TABLE_NOTE.split(". ", 1)[1], block
        assert "<th>rule</th><th>value</th><th>source</th><th>datasets_left_out</th>" in block and \
            "<td>normal samples only</td><td>yes</td><td>the user's request</td><td>12</td>" in block and \
            "<td>a rule with &lt;b&gt; and | in it</td><td>*x*</td>" in block, block
        assert md.index("\n## Summary\n") < md.index("\n## Rules applied\n") < md.index("\n## Main figures\n")
        assert "| rule | value | source | datasets_left_out |" in md and "(`01-survey/rules_applied.tsv`)" in md and \
            "| a rule with <b> and \\| in it | *x* | default | 1 |" in md, md[:900]
        # a long table: the first rows, and how many more
        write("01-survey/rules_applied.tsv", "rule\tsource\n" + "".join(f"r{i}\tdefault\n" for i in range(R.RULES_ROWS + 3)))
        (t,) = R.rules_tables(ROOT, SL.read_log(ROOT))
        assert (t["step"], len(t["rows"]), t["more"]) == (1, R.RULES_ROWS, 3)
        write("01-survey/rules_applied.tsv", "rule\tsource\n")                       # a header alone: no table
        assert R.rules_tables(ROOT, SL.read_log(ROOT)) == []

        # 4. the section and the table: the words of the notes are shown, and nothing is printed
        out, page, md = session("rules-both", table=True, notes=RULES_NOTES)
        assert "Rules applied" not in out and "The notes hold no list" not in page and \
            "<li>Normal samples only (the user's request)" in page

        # the skill and the page of the docs say the same about the section, in the same words
        texts = [" ".join(open(os.path.join(REPO_ROOT, *parts), encoding="utf-8").read().split())
                 for parts in (("skills", "present-results", "SKILL.md"), ("docs", "presenting_results.md"))]
        para = [t[t.index("**Rules applied.**"):t.index("the page is written all the same.")] for t in texts]
        assert para[0] == para[1], "skills/present-results/SKILL.md and docs/presenting_results.md differ"
        for words in ("One line per rule: the rule, where it came from, and how many Datasets it left out.",
                      "There are three kinds of rule, and each line says which it is:",
                      "**The user's request**: a rule the user stated. It is the user's also when it says the same "
                      "as a default and no setting had to change.",
                      "**A default**: a rule that applied because the user said nothing. Say how to state another.",
                      "**Always kept**: a rule that a skill keeps because a comparison is not sound without it",
                      "Do not say that it can be changed, and do not call it a default.",
                      "take the counts from it, but not the kind: the table says where each value was set",
                      "directly under the summary, above \"Main figures\"", "`rules_applied.tsv`"):
            assert words in para[0], words
        for t in texts:
            assert "## Rules applied - Normal samples only (the user's request): left out 41 Datasets." in t
            assert "- The same genes on every panel (always kept): left out 2 technologies." in t
            assert not re.search(r"\bshipped\b", t, re.I)

        # 5. a session without a survey or a panel figure: no such line
        out, page, md = session("rules-other", survey=False, notes="Summary.\n")
        assert "Rules applied" not in out and "Rules applied" not in page, out

        # 6. other ways to write the heading: the list is found, shown once under the summary, and nothing is said
        item = "- Normal samples only (the user's request): left out 12 Datasets."
        for i, (head, tail) in enumerate((("### Rules applied", ""), ("## Rules", ""), ("## Applied rules", ""),
                                          ("## Rules:", ""), ("#### The rules applied in the survey", ""),
                                          ("## Rules Applied:", "\n## Rules applied\n- A second part.\n"))):
            text = f"Summary.\n\n{head}\n{item}\n\n## Step 2\nThe figure.\n{tail}"
            out, page, md = session(f"rules-head{i}", table=True, notes=text)
            assert "Rules applied" not in out and "The notes hold no list" not in page, (head, out)
            assert re.findall(r"<h[1-6]>([^<]*[Rr]ules[^<]*)</h[1-6]>", page) == ["Rules applied"], head
            block = page[page.index('<section class="rules">'):page.index('<nav class="main">')]
            assert "<li>Normal samples only (the user's request): left out 12 Datasets.</li>" in block and \
                page.count("Normal samples only (the user") == 1 and md.count("## Rules applied") == 1, head
            summary = page[page.index('<section class="summary">'):page.index('<section class="rules">')]
            assert "Normal samples" not in summary and ("A second part." in block) == bool(tail), head
        # a heading that only begins with the word is not the list, and neither is a deeper heading of a step
        notes_file = os.path.join(TMP, "heads.md")
        with open(notes_file, "w", encoding="utf-8") as fh:
            fh.write("Summary.\n\n### Detail\nStays in the summary.\n\n## Rules of thumb\nNot the list.\n\n"
                     "## Step 2\nThe figure.\n\n### Rules for the field\nStays in the step.\n")
        notes = R.read_notes(notes_file)
        assert notes["rules"] == "" and notes["rules_head"] is None and "### Detail" in notes["summary"] and \
            [h for h, _ in notes["more"]] == ["Rules of thumb"] and "### Rules for the field" in notes["steps"][2], notes

        # 7. the heading with nothing under it: the line says that, not that the section is missing
        out, page, md = session("rules-empty", table=True, notes="Summary.\n\n## Rules applied\n\n## Step 2\nThe figure.\n")
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and "has nothing under its heading 'Rules applied', and this session ran" in line[0] \
            and "has no '## Rules applied' section" not in line[0] and \
            line[0].endswith("the table 01-survey/rules_applied.tsv of step 1 in its place."), out
        assert page.count("<h2>Rules applied</h2>") == 1 and "The notes hold no list of the rules." in page

        # 8. two steps with a table each: one sentence above both, each table under its step, and the line names both
        out, page, md = session("rules-two", table=True, notes="Summary.\n")
        SL.append(ROOT, entry(3, "A second survey", "03-survey", [
            write("03-survey/rules_applied.tsv", "rule\tsource\nwhole organs only\tthe user's request\n")],
            script="catalog_survey.py"))
        code, out, err = _report(ROOT, "--name", "rules-two")
        assert code == 0 and err == "", (code, err)
        page = open(os.path.join(ROOT, "rules-two-summary.html"), encoding="utf-8").read()
        md = open(os.path.join(ROOT, "index.md"), encoding="utf-8").read()
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and line[0].endswith("Until then the page shows the tables 01-survey/rules_applied.tsv of "
                                                   "step 1 and 03-survey/rules_applied.tsv of step 3 in their place."), out
        block = page[page.index('<section class="rules">'):page.index('<nav class="main">')]
        assert block.count("The notes hold no list of the rules.") == 1 and \
            "These are the tables that steps 1 and 3 wrote themselves. " + R.RULES_TABLE_NOTE in block and \
            "Step 1 (<code>rules-two-results/01-survey/01-survey.rules_applied.tsv</code>)" in block and \
            "Step 3 (<code>rules-two-results/03-survey/03-survey.rules_applied.tsv</code>)" in block and \
            "<td>whole organs only</td>" in block and R.page_problems(page) == [], block
        assert md.count("The notes hold no list of the rules.") == 1 and "\nStep 3 (`03-survey/rules_applied.tsv`)\n" in md
    finally:
        ROOT = saved


CHECKS = [check_markdown, check_page, check_zip, check_names_and_large_files, check_notes_failed_runs_and_titles,
          check_options_and_stops, check_what_the_review_found, check_a_failed_run_without_step,
          check_a_session_of_many_figures, check_the_size_limit_holds, check_a_step_without_a_mark_keeps_its_size,
          check_a_figure_too_large_is_shown_as_its_preview, check_the_page_uses_its_room, check_the_compact_zip,
          check_the_panel_script_and_the_page, check_rules_applied]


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
