#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order); the checks of the two pages
#   2026-12-15 (the summary page and the record page). Transform: author. See PROVENANCE.tsv.
"""report.py: the files handed over at the end of a session (<name>-summary.html, the page to read;
<name>-record.html, every step; <name>-results.zip), with index.html and index.md, from a log and files made here.

Checked, for notes in the format of today (check_the_notes_of_today, check_the_two_pages, check_the_advice,
check_the_limit_of_each_page): every heading and field line of notes.md; the summary page part by part and in its
order (kicker, headline, standfirst, answer, the strip at a glance, key counts, source; the introduction with its
folds of terms and of the request; the overview; the findings with tags, claim, figure, crop, legend and details;
the switcher, the table and more figures; the limits; the next steps with a prompt to copy; the way to the record
page); the record page beside it, which names a figure that page one shows and does not hold it twice; index.md
in the order of the pages; request.md on both pages and in the ZIP; the two scripts of a page and no other,
pictures inside the page, no network; every sentence of advice and every warning about a file the notes name;
both pages under their limits, the figures of the findings the largest; the compact ZIP; the same bytes on a
second run; a file that report.py did not write never overwritten.

Checked, for notes in the earlier format (no '## Findings'; they still build, with one sentence of advice): the
steps in order with a contents list on the record page, the picture inside the page, the caption as HTML under
it, the first rows of a small table, a large table only listed, the printed text of a step, the notes of the
agent, a file written again by a later step, a large picture reduced and marked, smaller previews above the size
limit, the small Markdown converter; the ZIP (one top folder, the step folders in order, both pages, index.md and
a list of every file with its size), the files it leaves out and the option that puts them in, file names that
are used twice, the session name, a note for a step that does not exist, a run that failed, and titles with
Markdown signs in index.md. The section "Rules applied" of the notes on the record page, the line printed when it
is missing, and a step's rules_applied.tsv shown in its place.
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


OLD_FORMAT = "has no '## Findings' section, so the summary page shows only the title and the text before"


def quiet(err):
    """What a run printed as warnings, without the one sentence about notes in the earlier format (the notes of
    most checks here are in that format; check_page and check_the_earlier_format read the sentence itself)."""
    return "".join(ln for ln in err.splitlines(True) if OLD_FORMAT not in ln)


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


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
    info = {}
    front_path, zip_path, page_path, index_path, md_path = map(str, R.build(ROOT, name="toy", report=info))
    front, page = read(front_path), read(page_path)
    assert os.path.basename(front_path) == "toy-summary.html" and os.path.dirname(front_path) == ROOT
    assert os.path.basename(page_path) == "toy-record.html" and os.path.dirname(page_path) == ROOT
    assert os.path.basename(zip_path) == "toy-results.zip" and os.path.basename(index_path) == "index.html"
    assert read(index_path) == front                                  # the old name holds the summary page
    assert R.page_problems(page) == [] and R.page_problems(front) == [] and info["problems"] == []
    # notes in the earlier format: the summary page is the title, the text as the answer and the way to the
    # record page, which holds every step as before; one sentence of advice says what is missing
    assert info["format"] == "old" and info["figures"] == 0 and info["record_figures"] == 3
    assert len(info["advice"]) == 1 and OLD_FORMAT in info["advice"][0] and \
        "Missing: '## Introduction', '## Findings', '## Limits', '## Next steps', and request.md (the user's " \
        "request, word for word)." in info["advice"][0], info["advice"]
    assert "<h1>Toy analysis of two regions</h1>" in front and \
        '<div class="lead plain"><p>The overall summary, with <strong>one</strong> bold word.</p></div>' in front
    assert front.count('<a href="toy-record.html" data-keep-theme>') == 2 and "<img" not in front and \
        'id="intro"' not in front and 'id="findings"' not in front
    assert '<a class="back" href="toy-summary.html" data-keep-theme>Back to the summary</a>' in page
    for one in (front, page):                              # the mark of report.py, where written_by_report looks
        assert one.startswith("<!DOCTYPE html>") and '<meta name="generator" content="cartoagent-lite report">' \
            in one[:1000] and "Toy analysis of two regions</title>" in one[:1000]
        assert '<html lang="en" class="no-js">' in one[:200]
    assert SL.written_by_report(front_path) and SL.written_by_report(page_path)
    assert "All the files are in <code>toy-results.zip</code>; a path on this page is the file's place inside " \
           "that ZIP." in page[page.index('id="about"'):]
    assert f"<li><code>{DATASET}</code></li>" in page and page.count(f"<li><code>{DATASET}") == 1
    assert "prefers-color-scheme: dark" in page
    # in order, with a contents list that links to each step
    places = [page.index(f'<article class="rstep" id="step-{n}">') for n in (1, 2, 3, 4, 5)]
    assert places == sorted(places)
    assert re.findall(r"<h2>(.*?)</h2>", page) == ["Dataset", 'Steps <span class="out">(5)</span>', "Not verified",
                                                  "About this page"]
    heads = re.findall(r'<span class="n">(\d+)</span><div>\s*<h3>(.*?)</h3>', page)
    assert heads == [("1", "What the Dataset holds"), ("2", "DAPI &amp; cell outlines"),
                     ("3", "Factor composition of regions"), ("4", "First run into plain"),
                     ("5", "Second run into plain")], heads
    NAV = '<nav class="contents steps-list"'
    nav = page[page.index(NAV):page.index("</nav>", page.index(NAV))]
    # the Dataset first, then the list of the main figures (the steps whose figure has a caption), then the
    # contents, then the steps
    start = page.index('<nav class="main steps-list"')
    main = page[start:page.index("</nav>", start)]
    assert re.findall(r'href="#([a-z]+-\d)"', main) == ["step-2", "step-3", "step-5"], main
    assert page.index("<h1>") < page.index('id="datasets"') < start < page.index(NAV) < places[0]
    assert re.findall(r'href="#([a-z]+-\d)"', nav) == ["step-1", "step-2", "step-3", "step-4", "step-5", "more-1"]
    assert '<a href="#step-2">2. DAPI &amp; cell outlines</a>' in nav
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
    assert '<span class="n">1</span><div>\n<h3>What the Dataset holds</h3>' in one
    assert '<details class="plain"><summary>Command</summary><pre class="wrap">python3 cartoagent_lite/datasets.py --dataset ' \
           f"{DATASET} --out-dir results --step x&lt;1&gt;</pre></details>" in one
    assert "<li>The names are drafts.</li>" in page[page.index('id="more-1"'):]
    # a file a later step wrote again is shown there only
    assert "written again in step 5" in step[4] and "<img" not in step[4] and "The second run." in step[5]
    # a local page: its own two scripts and no other, nothing fetched, no link but to the page beside it
    for one in (front, page):
        assert re.findall(r"<script[^>]*>", one) == ["<script>", "<script>"] and "<link" not in one and \
            "@import" not in one and "url(" not in one and "http://" not in one
        assert re.findall(r"<script>(.*?)</script>", one, re.S) == [R.RP.BOOT, R.RP.SCRIPT]
        assert re.findall(r'src="(?!data:image/)[^"]*"', one) == [], "a picture is not inside the page"
    assert set(re.findall(r'href="(?!#)[^"]*"', page)) == {'href="https://github.com/Yichen-Si/punkst"',
                                                           'href="toy-summary.html"'}       # the caption's, the way back
    assert set(re.findall(r'href="(?!#)[^"]*"', front)) == {'href="toy-record.html"'}
    # index.md: the same content and order, the pictures as links
    md = open(md_path, encoding="utf-8").read()
    assert md.startswith("# Toy analysis of two regions\n") and f"- `{DATASET}`" in md
    heads = re.findall(r"(?m)^## (.*)$", md)
    assert "inside: `toy-summary.html` (the summary) and `toy-record.html` (every step)." in md
    assert heads == ["Summary", "Main figures", "Dataset", "Contents", "1. What the Dataset holds",
                     "2. DAPI & cell outlines",
                     "3. Factor composition of regions", "4. First run into plain", "5. Second run into plain",
                     "Not verified"], heads
    assert "![Figure 2.1](<02-overlay/map.overlay.figure.png>)" in md and "### Toy map: dapi + cells" in md
    assert "| roi 0 | factor 0 | 0.00 |" in md and "roi 8" not in md and "12 **cell boundaries**" in md
    assert "data:image" not in md and "The map shows the box." in md
    # a second run writes the same page, and says which two files to hand over, by their full paths
    first = [open(p, "rb").read() for p in (front_path, page_path, index_path, md_path, zip_path)]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = R.main([ROOT, "--name", "toy"])
    lines = out.getvalue().splitlines()
    # the advice is printed as one warning, and it is the only one
    assert code == 0 and err.getvalue() == f"warning: {info['advice'][0]}\n" and quiet(err.getvalue()) == "", \
        err.getvalue()
    assert lines[0].startswith(f"summary page: {front_path} (") and lines[0].endswith(", 0 figures inside)"), lines
    assert lines[1].startswith(f"record page: {page_path} (") and lines[1].endswith(", 3 figures inside)"), lines
    assert lines[2].startswith(f"full results: {zip_path} (") and lines[2].endswith(" files)"), lines
    assert lines[3] == f"also written: {index_path}, {md_path}", lines
    assert lines[4] == "Hand over the summary page and the ZIP, by these full paths. The summary page links to the " \
        "record page, which must stay in the same folder (both pages are also inside the ZIP). Nothing was " \
        "uploaded.", lines
    assert lines[5] == "note: no '## Step N' text in the notes for steps 1, 3, 4, 5.", lines
    # byte for byte the same on a second run: both pages, index.html, index.md and the ZIP
    assert [open(p, "rb").read() for p in (front_path, page_path, index_path, md_path, zip_path)] == first
    assert sorted(n for n in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, n))) == [
        "index.html", "index.md", SL.NOTES_NAME, SL.LOG_NAME, "toy-record.html", "toy-results.zip",
        "toy-summary.html"]
    assert len(SL.read_log(ROOT)) == 5                        # the report is not a step
    # another session name: the two files of the earlier name are removed, a file of the user's is not
    write("mine-summary.html", "<html>my own page</html>")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([ROOT, "--name", "second run!"]) == 0
    names = sorted(n for n in os.listdir(ROOT) if n.endswith((".html", ".zip")))
    assert names == ["index.html", "mine-summary.html", "second-run-record.html", "second-run-results.zip",
                     "second-run-summary.html"], names
    os.remove(os.path.join(ROOT, "mine-summary.html"))
    # the name when none is given: the folder (with the one above a folder called results) and the first day
    assert R.session_name(ROOT, SL.read_log(ROOT)) == f"{os.path.basename(TMP)}-results-20261202-1001"
    assert R.session_name(os.path.join(TMP, "kidney-box"), SL.read_log(ROOT)) == "kidney-box-20261202-1001"
    assert R.session_name(ROOT, [{"step": 1}]) == f"{os.path.basename(TMP)}-results"
    # two folders of one name: the same name only when the first steps began in the same minute
    later = [dict(SL.read_log(ROOT)[0], time="2026-12-02T10:02:59-05:00")]
    assert R.session_name("/a/projB/results/kidney", later) == "kidney-20261202-1002" != \
        R.session_name("/a/projA/results/kidney", SL.read_log(ROOT))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([ROOT, "--name", "toy"]) == 0


def check_zip():
    """One top folder; the page, index.md, the notes, the log and the list of files; the step folders in order."""
    zip_path = os.path.join(ROOT, "toy-results.zip")
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        assert z.testzip() is None and all(n.startswith("toy-results/") for n in names), names
        assert names[:6] == [f"toy-results/{n}" for n in ("toy-summary.html", "toy-record.html", "index.md",
                                                          SL.LOG_NAME, SL.NOTES_NAME, "MANIFEST.tsv")], names[:6]
        rest = names[6:]
        assert rest == sorted(rest) and [n.split("/")[1] for n in rest] == \
            ["01-dataset"] + ["02-overlay"] * 5 + ["03-composition"] * 6 + ["plain"] * 2, rest
        assert "toy-results/index.html" not in names and not any(n.endswith(".zip") for n in names)
        page = z.read("toy-results/toy-record.html").decode("utf-8")
        assert page == read(ROOT, "toy-record.html")
        assert z.read("toy-results/toy-summary.html").decode("utf-8") == read(ROOT, "toy-summary.html")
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
        assert "inside: `toy-summary.html` (the summary) and `toy-record.html` (every step)." in md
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
        _, zip_path, page_path = map(str, R.build(root, name="two", large_mb=0.002, report=info)[:3])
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
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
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
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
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
        assert quiet(err.getvalue()) == f"warning: {SL.NOTES_NAME} has a note for step 7, but the log has no step " \
                                        "7; the note is shown on the record page, after the steps.\n", err.getvalue()
        assert "note: no '## Step N' text in the notes for step 1." in out.getvalue()
        assert "note: 1 run failed after writing files" in out.getvalue()
        page = open(os.path.join(root, "odd-record.html"), encoding="utf-8").read()
        heads = re.findall(r"<h[23]>(.*?)</h[23]>", page)
        assert heads == ["Dataset", 'Steps <span class="out">(2)</span>', "Counts_per_region [draft] *new* &lt;b&gt; | # `x`",
                         "The map, run again", "Note for step 7 (the log has no step 7)", "Not *verified* yet",
                         "Runs that failed", "About this page"], heads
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
                               '<a href="http://example.org/">u</a><script>1</script>'
                               '<script src="https://example.org/x.js"></script>'
                               f'<script>{R.RP.BOOT}</script><script>{R.RP.SCRIPT}</script>'
                               '<a href="odd-record.html?theme=dark#step-2">r</a><a href="odd-summary.html">s</a>'
                               '<a href="../odd-record.html">up</a><a href="other.html">o</a>'
                               '<p style="background: url(x.png)">p</p>') == [
            "a picture is not inside the page: 02-map/a.png",
            "a link leads to a file or an address that is not https: 02-map/whole.tsv",
            "a link leads to a file or an address that is not https: http://example.org/",
            "the page holds script that is not the page's own",
            "a script loads https://example.org/x.js",
            "a link leads to a file or an address that is not https: ../odd-record.html",
            "a link leads to a file or an address that is not https: other.html",
            "a p loads a file through its style"]
        assert R.page_problems("<style>@import 'x.css';</style>") == ["the page's style loads a file"]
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
                                                   "folder") for ln in quiet(r.stderr).splitlines()), r.stderr
    assert r.stderr.startswith(f"warning: {other} {OLD_FORMAT}"), r.stderr       # the advice names the notes file
    name = R.session_name(ROOT, SL.read_log(ROOT))
    assert r.stdout.startswith(f"summary page: {os.path.join(ROOT, name)}-summary.html (") and \
        f"\nrecord page: {os.path.join(ROOT, name)}-record.html (" in r.stdout and \
        f"\nfull results: {os.path.join(ROOT, name)}-results.zip (" in r.stdout
    # notes without any '## Step N': the reminder names the file (it is printed when it matters most)
    assert f"note: no step has a '## Step N' text in {other}; write the short finding of each step there" in \
        r.stdout and "note: no '## Step N' text in the notes for step" not in r.stdout, r.stdout
    assert not os.path.exists(os.path.join(ROOT, "toy-summary.html")) and \
        not os.path.exists(os.path.join(ROOT, "toy-record.html"))          # the files of the earlier name are gone
    front, page = read(ROOT, "index.html"), read(ROOT, name + "-record.html")
    assert "<h1>Another &lt;title&gt;</h1>" in page and "<h1>Another &lt;title&gt;</h1>" in front and \
        "<p>Only a summary.</p>" in front and "Not verified" not in page
    assert len(embedded(page)) == 2 and "m.composition.png</code> <span>figure, no longer there</span>" in page
    assert "Composition of 2 regions." in page                 # the caption without its figure is still shown
    # a large main figure goes in whole while the page has room for it: the page uses the room it has
    picture("02-overlay/map.overlay.figure.png", size=(3000, 1500))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([ROOT, "--name", "toy"]) == 0
    page = read(ROOT, "toy-record.html")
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
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([ROOT, "--max-mb", "0.001"]) == 0
    page = read(ROOT, name + "-record.html")
    # a limit that no picture fits under: every figure is named where it would stand, none is inside
    assert "would make this page larger than 0.001 MB" in page and embedded(page) == [] and "<img" not in page
    assert "the last 2 figures are not shown; each is named where it would stand" in page
    assert page.count("Not shown: left out to keep this page under its size limit. The file is in the ZIP") == 2
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        assert R.main([ROOT]) == 0
    page = read(ROOT, name + "-record.html")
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
    return code, out.getvalue(), quiet(err.getvalue())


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
        page = open(os.path.join(root, "review-record.html"), encoding="utf-8").read()
        # the picture above the cap: named under its number, the top of the page says so, the page stays small
        one = page[page.index('id="step-1"'):page.index('id="step-2"')]
        assert "Not shown: the picture is 15,000 × 12,000 pixels, above the 100 million pixels" in one and \
            "The file is in the ZIP at the path above." in one
        assert "1 figure is not shown on this page, because it is too large to make smaller here" in page
        # the picture of 9,500 pixels is a figure of an open step and the page has room: up to MAIN_SIDE pixels
        assert sorted(Image.open(io.BytesIO(b)).size for b in embedded(page)) == [(40, 30), (40, 30), (40, 30),
                                                                                  (R.MAIN_SIDE, R.MAIN_SIDE)]
        assert "Shown smaller" not in page and os.path.getsize(os.path.join(root, "review-record."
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
        links = re.findall(r'<a (?:class="[^"]*" )?href="([^"]*)"', page)
        assert 'href="evil.html"' in page and links == [
            "review-summary.html", "#datasets", "#steps", "#about", "review-summary.html",
            "#step-2", "#step-1", "#step-2", "#step-3", "https://example.org/x", "review-summary.html"], links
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
        page = open(os.path.join(root, "f-record.html"), encoding="utf-8").read()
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
        page = open(os.path.join(root, "bench-record.html"), encoding="utf-8").read()
        assert R.page_problems(page) == []
        places = [page.index(f'<article class="rstep" id="step-{n}">') for n in (1, 3, 6, 7, 8, 9)]
        assert places == sorted(places) and 'id="step-2"' not in page and 'id="step-5"' not in page
        step = {n: page[a:b] for n, a, b in zip((1, 3, 6, 7, 8, 9), places, places[1:] + [len(page)])}
        # the runs into the folder of step 1 are step 1: its title, three runs, their notes; shown folded
        one = step[1]
        assert "<h3>Overviews to find the field</h3>" in one and " · 3 runs · " in one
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
        main = page[page.index('<nav class="main steps-list"'):]
        main = main[:main.index("</nav>")]
        assert re.findall(r'href="#step-(\d)"', main) == ["3", "7", "9"], main
        start = page.index('<details class="datasets plain">')
        sets = page[start:page.index("</details></details>", start)]
        # from the log, from a command line, and from the caption and the spec of a step with pictures; those of
        # the main figures first, then, folded, one named only in a working step (a screen)
        assert "<summary>Datasets of the main figures (6)</summary>" in sets and \
            all(f"<code>{a}</code>" in sets for a in ADDRESSES + [DATASET]), sets
        assert sets.index("<summary>1 more Dataset named only in other steps (candidates, overviews, screens)"
                          "</summary>") < sets.index(f"<code>{SCREENED}</code>") and \
            max(sets.index(f"<code>{a}</code>") for a in ADDRESSES) < sets.index(f"<code>{SCREENED}</code>")
        NAV = '<nav class="contents steps-list" aria-label="All steps"><details class="plain" open>'
        assert page.index("<h1>") < page.index('class="datasets plain"') < page.index('<nav class="main steps-list"') \
            < page.index(NAV) < places[0]
        nav = page[page.index(NAV):places[0]]
        assert nav.count("working material</span>") == 3 and len(re.findall(r'href="#step-\d"', nav)) == 6
        assert len(embedded(page)) + len(re.findall(r'src="data:image/jpeg', page)) == 9      # 3 + 1 + 1 + 1 + 2 + 1
        # the driver is in a working folder, so it is not in the ZIP: said on screen, at the top and at each step
        words = "made by a script that is not in the ZIP: /sandbox/session/results/work/driver.py"
        assert f"warning: steps 8 and 9 were {words}. Save a script of your own" in err, err
        head = page[page.index('id="about"'):]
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
        assert '<p class="fig-label">Figure 3.1. Hippocampus on 4 technologies<span class="path"><code>bench-results/' \
            "03-hippocampus/03-hippocampus.figure.png</code></span></p>" in step[3], \
            re.findall(r'<p class="fig-label">.*?</p>', step[3])
        # saved inside the results folder, outside work/: in the ZIP, and no warning
        write("scripts/driver.py", "print('the driver')\n")
        code, out, err = _report(root, "--name", "bench")
        assert code == 0 and "not in the ZIP" not in err, err
        page = open(os.path.join(root, "bench-record.html"), encoding="utf-8").read()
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
            path = os.path.join(root, "heavy-record.html")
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
            # under the limit; below what the text, the style and the script of the page weigh, no picture is in
            assert size <= max_mb * 1024 * 1024 or (not sides and size < 80_000), (share, size, info["size"])
            assert R.page_problems(page) == []
            how = info["size"]
            assert how and how["results"] == 2 and how["working"] == 8
            results = [v for k, v in sides.items() if k in ("2.1", "4.1")]
            working = [v for k, v in sides.items() if k not in ("2.1", "4.1")]
            # result figures are never smaller than working pictures, and go last
            assert not working or (len(results) == 2 and min(results) >= max(working)), (share, sides)
            assert not how["dropped"] or not working
            assert (len(working) == 8) == bool(how["working_side"]) and len(working) in (0, 8)
            head = page[page.index('id="about"'):]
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
            assert info["record_figures"] == len(sides) and info["not_shown"] == 10 - len(sides) and info["figures"] == 0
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
        whole = os.path.getsize(os.path.join(root, "whole-record.html"))
        max_mb = whole * 0.55 / 1024 / 1024
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            R.build(root, name="whole", max_mb=max_mb, with_zip=False, report=info)
        path = os.path.join(root, "whole-record.html")
        page = open(path, encoding="utf-8").read()
        assert os.path.getsize(path) <= max_mb * 1024 * 1024
        how = info["size"]
        assert how and how["results"] == 4 and how["working"] == 4, how
        head = page[page.index('id="about"'):]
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
        page = open(os.path.join(root, "s-record.html"), encoding="utf-8").read()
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
        page = open(os.path.join(root, "s-record.html"), encoding="utf-8").read()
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
        page = open(os.path.join(root, "s-record.html"), encoding="utf-8").read()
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
        size = os.path.getsize(os.path.join(root, "room-record.html"))
        assert 0.8 * max_mb * 1024 * 1024 < size <= max_mb * 1024 * 1024, (size, max_mb)
        assert info["shown"][fig][0] > 2000
        # a main figure is marked as one (it may use the width of the page); a working picture stays in its fold
        page = open(os.path.join(root, "room-record.html"), encoding="utf-8").read()
        assert page.count('<figure class="rfig main">') == 1 and 'figure.png" src="data:image/' in page and \
            page.count("<figure ") == 2 and page.index('<details class="working">') < page.index('alt="Figure 2.1') \
            and R.page_problems(page) == []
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
            page = z.read("c-compact/c-record.html").decode("utf-8")
            lean_front = z.read("c-compact/c-summary.html").decode("utf-8")
            manifest = [r.split("\t") for r in z.read("c-compact/MANIFEST.tsv").decode("utf-8").splitlines()]
            md = z.read("c-compact/index.md").decode("utf-8")
        assert names[:6] == [f"c-compact/{n}" for n in ("c-summary.html", "c-record.html", "index.md", SL.LOG_NAME,
                                                        SL.NOTES_NAME, "MANIFEST.tsv")], names[:6]
        assert sorted(names[6:]) == [f"c-compact/{n}" for n in (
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
        full_page = read(root, "c-record.html")
        assert page != full_page and embedded(page) == embedded(full_page) and R.page_problems(page) == []
        # the summary page of the compact ZIP names the compact ZIP, and links to the record page beside it
        assert R.page_problems(lean_front) == [] and "<code>c-compact.zip</code>" in lean_front and \
            'href="c-record.html"' in lean_front and "<code>c-results.zip</code>" in read(root, "c-summary.html")
        head = page[page.index('id="about"'):]
        assert "It is the record page of the compact ZIP <code>c-compact.zip</code>" in head and \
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
        plan = R.plan_zip(root, SL.read_log(root, failed=None),
                          own=("c-summary.html", "c-record.html", "index.md", "MANIFEST.tsv"))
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
            assert z.read("c-results/c-record.html").decode("utf-8") == full_page
            assert z.read("c-results/c-summary.html").decode("utf-8") == read(root, "c-summary.html")
        assert len(full) == 6 + 11 and "c-results/01-grid/figure.png" in full and "compact" not in full_page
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
        with_compact = [read(root, "c-summary.html"), read(root, "c-record.html")]
        code, out, err = _report(root, "--name", "c")
        assert code == 0 and not os.path.exists(small_zip) and "compact results" not in out
        # the page is the same with and without --compact, also when the limit of the page decides the sizes: the
        # room for the pictures is that of the longer page in both runs
        assert [read(root, "c-summary.html"), read(root, "c-record.html")] == with_compact
        pages = []
        for more in ((), ("--compact",)):
            code, out, err = _report(root, "--name", "c", "--max-mb", "1.2", *more)
            assert code == 0 and "would make the record page larger than 1.2 MB" in out, out + err
            pages.append(read(root, "c-record.html"))
        with zipfile.ZipFile(small_zip) as z:
            lean_page = z.read("c-compact/c-record.html")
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
    page = open(os.path.join(root, "joined-record.html"), encoding="utf-8").read()
    assert R.page_problems(page) == [] and info["main"] == [2] and info["working"] == [1]
    step = page[page.index('id="step-2"'):]
    cap = next(c for c in re.findall(r"<figcaption>.*?</figcaption>", step, re.S) if "reader needs" in c)
    assert "<strong>Islets on 2 technologies.</strong>" in cap and "<details><summary>Settings</summary>" in cap \
        and cap.index("What the reader needs") < cap.index("<summary>Settings") < cap.index("#ff0000"), cap
    assert 'alt="Figure 2.1: figure.png"' in step and 'alt="Figure 2.2: field_locations.png"' in step, \
        re.findall(r'alt="[^"]*"', step)
    # the grid is labelled with the step's title, the picture beside it with its file name
    labels = re.findall(r'<p class="fig-label">(Figure 2\.\d\. [^<]*)<span class="path">', step)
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
    """The section "Rules applied" of the notes is a block of its own on the record page, after the Datasets and
    above the main figures, and in index.md, and not at the end of the page. Without the section, after a survey or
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
        page = open(os.path.join(ROOT, f"{name}-record.html"), encoding="utf-8").read()
        assert R.page_problems(page) == []
        return out, page, open(os.path.join(ROOT, "index.md"), encoding="utf-8").read()

    try:
        # 1. the section of the notes: its own block, under the summary, above the main figures
        out, page, md = session("rules-notes", notes=RULES_NOTES)
        assert "Rules applied" not in out, out
        heads = re.findall(r"<h2>(.*?)</h2>", page)
        assert heads == ["Dataset", "Rules applied", 'Steps <span class="out">(2)</span>', "Not verified",
                         "About this page"], heads
        assert page.index("<h1>") < page.index('id="datasets"') < page.index('<section class="section rules" id="rules"') < \
            page.index('<nav class="main steps-list"') < page.index('<nav class="contents')
        assert "Normal samples only" not in read(ROOT, "rules-notes-summary.html")     # the rules are on the record
        block = page[page.index('<section class="section rules" id="rules"'):page.index('<nav class="main steps-list"')]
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
        assert "Rules applied" not in page and "Rules applied" not in md and '<nav class="main steps-list"' in page

        # 3. no section, and the survey's own table is in its step folder: the block shows that table
        out, page, md = session("rules-table", table=True, notes="Summary.\n")
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and line[0].endswith("Until then the page shows the table 01-survey/rules_applied.tsv "
                                                   "of step 1 in its place."), out
        assert page.index("<h1>") < page.index('<section class="section rules" id="rules"') < page.index('<nav class="main steps-list"')
        block = page[page.index('<section class="section rules" id="rules"'):page.index('<nav class="main steps-list"')]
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
                      "`rules_applied.tsv`"):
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
            block = page[page.index('<section class="section rules" id="rules"'):page.index('<nav class="main steps-list"')]
            assert "<li>Normal samples only (the user's request): left out 12 Datasets.</li>" in block and \
                page.count("Normal samples only (the user") == 1 and md.count("## Rules applied") == 1, head
            summary = read(ROOT, f"rules-head{i}-summary.html")
            assert "Normal samples" not in summary and '<div class="lead plain"><p>Summary.</p></div>' in summary \
                and ("A second part." in block) == bool(tail), head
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
        page = open(os.path.join(ROOT, "rules-two-record.html"), encoding="utf-8").read()
        md = open(os.path.join(ROOT, "index.md"), encoding="utf-8").read()
        line = [ln for ln in out.splitlines() if "Rules applied" in ln]
        assert len(line) == 1 and line[0].endswith("Until then the page shows the tables 01-survey/rules_applied.tsv of "
                                                   "step 1 and 03-survey/rules_applied.tsv of step 3 in their place."), out
        block = page[page.index('<section class="section rules" id="rules"'):page.index('<nav class="main steps-list"')]
        assert block.count("The notes hold no list of the rules.") == 1 and \
            "These are the tables that steps 1 and 3 wrote themselves. " + R.RULES_TABLE_NOTE in block and \
            "Step 1 (<code>rules-two-results/01-survey/01-survey.rules_applied.tsv</code>)" in block and \
            "Step 3 (<code>rules-two-results/03-survey/03-survey.rules_applied.tsv</code>)" in block and \
            "<td>whole organs only</td>" in block and R.page_problems(page) == [], block
        assert md.count("The notes hold no list of the rules.") == 1 and "\nStep 3 (`03-survey/rules_applied.tsv`)\n" in md
    finally:
        ROOT = saved


NEW_NOTES = """# Does the toy tissue change with treatment?
Kicker: Toy disease · toy tissue · spatial transcriptomics
Standfirst: A comparison of treated and untreated toy tissue in four samples.
Source: Toy and colleagues 2026, https://example.org/toy

In four samples the treated tissue **kept its cells**, while one program
was **lower after treatment**. A second claim could not be checked.

## Key counts
- 4 | samples (2 control, 2 treated)
- 1,200 | genes

## Introduction
### The question
Why the toy tissue matters.

What we asked.
### The approach
What was done, as prose.
### What follows
First the cells (Finding 1), then the program (finding 2); Finding 9 is not a finding.

## Terms
- **Program**: a group of genes found together.
- **Share**: the percentage of molecules.

## Overview
Title: What shifts with treatment
Figure: 03-composition/m.composition.png
Shares per group; a caption with `code`.

## Findings
### Cells are kept after treatment
Tags: Holds; Solid (for "no loss"; the rise is not a finding); Higher in treated
Claim: Cells are not lost
Glance: No cell program was lower in treated samples.
Figure: 02-overlay/map.overlay.figure.png
Crop: 0-0.5
Look: #22d3ee cyan = program 1 (A, B); grey = everything else
We found no loss (**4.6% and 4.3%**). A second sentence, see Finding 2.
#### Details
- Clusters agree: q = 0.88.
- Source table: `03-composition/m.composition.tsv`.

### One program is lower after treatment
Tags: Runs the other way; Suggestive
Claim: The program increases
Figure: plain/again.png
Look: The treated samples are on the right.
The program fell from 3% to 1%.

### A new difference without a figure
Tags: Not in the study; Exploratory
It was seen in one sample only.

### The staining claim
Tags: Cannot be checked
Figure: 09-none/missing.png
No stain was run.

## Look for yourself
### Fields: One field per sample
Folder: 04-fields/a.panels | Program A
Folder: 04-fields/b.panels | Program B
Groups: control, treated
Legend[Program A]: #ff0000 red = program A; grey = the rest
Legend: one legend for the other set
### Table: Programs that differ
File: 03-composition/m.composition.tsv
Columns: roi=Region, fraction=Share
Sort: -fraction
Shares of the regions; names are drafts.
### More figures
- 03-composition/m.composition.png | Composition of the regions | Shares, not tests.
- 02-overlay/map.overlay.png | The map without its frame

## Limits
- **Sample size.** Two samples per group.
- **Names.** Drafts, not reviewed.

## Next steps
1. Settles: whether the loss is real.
   Prompt: Repeat the test with one value per sample.
2. A second step, with a longer prompt.
   Prompt:
   ```
   Draw the map again
   with <all> programs.
   ```

## Rules applied
- All samples kept (the user's request).

## Step 2
The map shows the box. Few molecules.

## Not verified
- The names are drafts.
"""
REQUEST = "Does the toy tissue change with treatment?\n\nCheck the claims of Toy et al. <2026> & show me.\n"


def make_new(root, request=True, notes=NEW_NOTES):
    """The toy results with four fields per set for the switcher, the notes in the format of today, and the
    request."""
    global ROOT
    ROOT = root
    make_results()
    files = []
    for k, group in enumerate(("control", "control", "treated", "treated")):
        for folder in ("a", "b"):
            files.append(picture(f"04-fields/{folder}.panels/s{k}-{group}.png", size=(50, 50), colour=(k * 50, 90, 9)))
    files.append(picture("04-fields/a.windows.png", size=(220, 60)))
    SL.append(root, entry(6, "Fields of every sample", "04-fields", files))
    write(SL.NOTES_NAME, notes)
    if request:
        write(SL.REQUEST_NAME, REQUEST)


def check_the_notes_of_today():
    """read_notes on the format of today: every heading and field line, and the earlier parts as before."""
    root = os.path.join(TMP, "new", "results")
    global ROOT
    saved = ROOT
    try:
        make_new(root)
        n = R.read_notes(os.path.join(root, SL.NOTES_NAME))
        assert n["format"] == "new" and n["title"] == "Does the toy tissue change with treatment?"
        assert n["kicker"] == "Toy disease · toy tissue · spatial transcriptomics" and \
            n["standfirst"] == "A comparison of treated and untreated toy tissue in four samples." and \
            n["source"] == "Toy and colleagues 2026, https://example.org/toy"
        assert n["summary"].startswith("In four samples the treated tissue **kept its cells**") and \
            n["summary"].endswith("could not be checked.") and "Kicker" not in n["summary"]
        assert n["counts"] == [("4", "samples (2 control, 2 treated)"), ("1,200", "genes")], n["counts"]
        assert [(k, label) for k, label, _ in n["intro"]] == [("question", "The question"), ("approach", "The approach"),
                                                             ("follows", "What follows")], n["intro"]
        assert n["intro"][0][2] == "Why the toy tissue matters.\n\nWhat we asked."
        assert n["terms"] == [("Program", "a group of genes found together."), ("Share", "the percentage of molecules.")]
        assert n["sections"] == ["counts", "findings", "intro", "limits", "look", "next", "overview", "terms"]
        assert n["overview"]["title"] == "What shifts with treatment" and \
            n["overview"]["figure"] == "03-composition/m.composition.png" and \
            n["overview"]["caption"] == "Shares per group; a caption with `code`." and n["overview"]["crop"] == "", \
            n["overview"]
        f = n["findings"]
        assert [x["heading"] for x in f] == ["Cells are kept after treatment", "One program is lower after treatment",
                                             "A new difference without a figure", "The staining claim"]
        tags = lambda found: [(t["kind"], t["key"], t["text"], t["note"]) for t in found]
        assert tags(f[0]["tags"]) == [("verdict", "holds", "Holds", ""),
                                      ("strength", "solid", "Solid", 'for "no loss"; the rise is not a finding'),
                                      ("other", "", "Higher in treated", "")], f[0]["tags"]
        assert f[0]["claim"] == "Cells are not lost" and f[0]["glance"] == "No cell program was lower in treated samples."
        assert f[0]["figure"] == "02-overlay/map.overlay.figure.png" and f[0]["crop"] == "0-0.5" and \
            f[0]["look"].startswith("#22d3ee cyan = program 1")
        assert f[0]["body"] == "We found no loss (**4.6% and 4.3%**). A second sentence, see Finding 2." and \
            f[0]["details"].startswith("- Clusters agree: q = 0.88.") and "Source table" in f[0]["details"]
        assert f[2]["figure"] == "" and f[2]["details"] == "" and f[2]["glance"] == "" and \
            tags(f[2]["tags"]) == [("verdict", "new", "Not in the study", ""), ("strength", "exploratory", "Exploratory", "")]
        assert tags(f[1]["tags"])[0] == ("verdict", "against", "Runs the other way", "") and \
            tags(f[3]["tags"]) == [("verdict", "unknown", "Cannot be checked", "")]
        look = n["look"]
        (sw,), (tb,) = look["switchers"], look["tables"]
        assert sw["title"] == "One field per sample" and sw["sets"] == [("04-fields/a.panels", "Program A"),
                                                                        ("04-fields/b.panels", "Program B")] and \
            sw["groups"] == ["control", "treated"], sw
        assert sw["legends"] == {"Program A": "#ff0000 red = program A; grey = the rest",
                                 None: "one legend for the other set"}, sw["legends"]
        assert tb["title"] == "Programs that differ" and tb["file"] == "03-composition/m.composition.tsv" and \
            tb["columns"] == "roi=Region, fraction=Share" and tb["sort"] == "-fraction" and \
            tb["caption"] == "Shares of the regions; names are drafts.", tb
        assert look["more"] == [("03-composition/m.composition.png", "Composition of the regions", "Shares, not tests."),
                                ("02-overlay/map.overlay.png", "The map without its frame", "")], look["more"]
        assert n["limits"].startswith("- **Sample size.** Two samples per group.")
        assert n["next"] == [{"what": "Settles: whether the loss is real.",
                              "prompt": "Repeat the test with one value per sample."},
                             {"what": "A second step, with a longer prompt.",
                              "prompt": "Draw the map again\nwith <all> programs."}], n["next"]
        # the parts for the record page are read as before
        assert n["rules"] == "- All samples kept (the user's request)." and n["steps"] == {
            2: "The map shows the box. Few molecules."} and n["more"] == [("Not verified", "- The names are drafts.")]
        # tags: the words of the three kinds, in any case; a note in brackets; any other text is a quiet tag
        assert tags(R.read_tags("holds in part; SOLID; New (seen once); up in disease")) == [
            ("verdict", "part", "Holds in part", ""), ("strength", "solid", "Solid", ""),
            ("verdict", "new", "New", "seen once"), ("other", "", "up in disease", "")]
        assert R.read_tags("") == [] and R.looks_like_file_name("t12-f96.abundance.png") and \
            R.looks_like_file_name("windows_neurons") and not R.looks_like_file_name("Share of each program")
    finally:
        ROOT = saved


def check_the_two_pages():
    """The summary page of notes in the format of today, part by part and in its order; the record page beside
    it; index.md; the ZIP; what is printed; and the same bytes on a second run."""
    root = os.path.join(TMP, "new", "results")
    global ROOT
    saved = ROOT
    try:
        make_new(root)
        R.TABLE_BYTES = 20_000
        info = {}
        front_path, zip_path, record_path, index_path, md_path = map(str, R.build(root, name="toy", report=info))
        front, record, md = read(front_path), read(record_path), read(md_path)
        assert info["format"] == "new" and info["request"] is True and info["problems"] == []
        assert R.page_problems(front) == [] and R.page_problems(record) == [] and read(index_path) == front
        # the one piece of advice: the figure of finding 4 is not there, so it is left off and the build goes on
        assert info["advice"] == ["finding 4: there is no file 09-none/missing.png in the results folder; the figure "
                                  "is left off the page."], info["advice"]
        # ---- one file each: the mark, the two scripts of the page and no other, pictures inside, no network
        for page in (front, record):
            assert page.startswith('<!DOCTYPE html>\n<html lang="en" class="no-js">') and \
                '<meta name="generator" content="cartoagent-lite report">' in page[:1000]
            assert re.findall(r"<script>(.*?)</script>", page, re.S) == [R.RP.BOOT, R.RP.SCRIPT] and \
                page.count("<script") == 2 and "<link" not in page and "url(" not in page and "@import" not in page
            assert re.findall(r'src="(?!data:image/)[^"]*"', page) == [] and "http://" not in page
            assert f"<style>\n{R.RP.CSS.strip()}\n</style>" in page and 'data-theme-toggle' in page and "report-theme" in page
        assert "<title>Does the toy tissue change with treatment?</title>" in front[:1000] and \
            "<title>Full record: Does the toy tissue change with treatment?</title>" in record[:1000]
        assert set(re.findall(r'href="(?!#)([^"]*)"', front)) == {"toy-record.html", "https://example.org/toy"}
        assert set(re.findall(r'href="(?!#)([^"]*)"', record)) == {
            "toy-summary.html", "toy-summary.html#finding-1", "toy-summary.html#finding-2", "toy-summary.html#overview",
            "toy-summary.html#look", "https://github.com/Yichen-Si/punkst"}
        # ---- the order of page one
        ids = re.findall(r'<(?:section|article)[^>]* id="([^"]+)"', front)
        assert ids == ["answer", "introduction", "overview", "findings", "finding-1", "finding-2", "finding-3",
                       "finding-4", "look", "limits", "next"], ids
        bar = front[front.index("<nav"):front.index("</nav>")]
        assert re.findall(r'<a href="#([^"]+)">([^<]+)</a>', bar) == [
            ("answer", "Summary"), ("introduction", "Introduction"), ("overview", "Overview"), ("findings", "Findings"),
            ("look", "Look for yourself"), ("limits", "Limits"), ("next", "Next steps")], bar
        part = lambda a, b=None: front[front.index(f'id="{a}"'):front.index(f'id="{b}"') if b else len(front)]
        # ---- 1. the summary: kicker, headline, standfirst, the answer with its key phrases, the strip, counts, source
        top = part("answer", "introduction")
        assert '<p class="label kicker">Toy disease · toy tissue · spatial transcriptomics</p>\n' \
               "<h1>Does the toy tissue change with treatment?</h1>\n" \
               '<p class="standfirst">A comparison of treated and untreated toy tissue in four samples.</p>' in top
        assert '<div class="lead"><p>In four samples the treated tissue <strong class="key">kept its cells</strong>, ' \
               'while one program was <strong class="key">lower after treatment</strong>. A second claim could not ' \
               "be checked.</p></div>" in top
        # a finding has a claim: the strip is of the claims, each row with its verdict in a word, linked to its finding
        assert '<span class="label">The claims, at a glance</span>' in top
        rows = re.findall(r'<li><a href="#(finding-\d)"><span class="v-n">(\d)</span><span>(.*?)</span>'
                          r'<span class="tag" data-verdict="(\w+)">([^<]+)</span></a></li>', top)
        assert rows == [
            ("finding-1", "1", '<span class="v-claim">Cells are not lost</span><span class="v-line">No cell program '
                               "was lower in treated samples.</span>", "holds", "Holds"),
            ("finding-2", "2", '<span class="v-claim">The program increases</span>', "against", "Runs the other way"),
            ("finding-3", "3", '<span class="v-claim">A new difference without a figure</span>', "new",
             "Not in the study"),
            ("finding-4", "4", '<span class="v-claim">The staining claim</span>', "unknown", "Cannot be checked")], rows
        assert '<dl class="counts" style="--n:2">\n<div><dt>4</dt><dd>samples (2 control, 2 treated)</dd></div>\n' \
               "<div><dt>1,200</dt><dd>genes</dd></div>\n</dl>" in top
        assert '<p class="source">Toy and colleagues 2026, <a href="https://example.org/toy" rel="noreferrer">' \
               "https://example.org/toy</a></p>" in top
        assert top.index("kicker") < top.index("<h1>") < top.index("standfirst") < top.index('class="lead"') < \
            top.index('class="verdicts"') < top.index('class="counts"') < top.index('class="source"')
        # ---- 2. the introduction: three parts, "Finding N" linked when there is such a finding, the two folds
        intro = part("introduction", "overview")
        assert re.findall(r'<div class="c-margin"><span class="label">([^<]+)</span>', intro) == [
            "The question", "The approach", "What follows"]
        assert "<p>Why the toy tissue matters.</p>\n<p>What we asked.</p>" in intro
        assert '<p>First the cells (<a href="#finding-1">Finding 1</a>), then the program (finding 2); Finding 9 is ' \
               "not a finding.</p>" in intro
        assert '<details class="fold terms">\n<summary>Terms used on this page</summary>' in intro and \
            "<dt>Program</dt><dd>a group of genes found together.</dd>" in intro
        # the request: word for word, nothing in it read as Markdown or HTML
        assert '<details class="fold request" id="request">\n<summary>The request, as written</summary>' in intro and \
            '<p class="said">Does the toy tissue change with treatment?\n\nCheck the claims of Toy et al. ' \
            "&lt;2026&gt; &amp; show me.</p>" in intro
        assert intro.count("<details") == 2 and " open" not in intro.replace("open(", "")
        # ---- 3. the overview: its title, the figure inside the page, the caption
        over = part("overview", "findings")
        (data,) = embedded(over)
        assert data == open(os.path.join(root, "03-composition", "m.composition.png"), "rb").read()
        assert "<h2>What shifts with treatment</h2>" in over and \
            '<figcaption class="legend">Shares per group; a caption with <code>code</code>.</figcaption>' in over
        # ---- 4. the findings
        head = part("findings", "finding-1")
        assert "Each finding also carries a strength tag (how far to trust it):" in head and re.findall(
            r'data-strength="(\w+)"', head) == ["solid", "suggestive", "exploratory"]     # the key: those in use
        one = part("finding-1", "finding-2")
        assert '<span class="f-no">1</span><span class="f-ref">Finding 1</span>' in one and \
            "<h3>Cells are kept after treatment</h3>" in one
        # a verdict in its colour with its word, a strength with its dots, any other tag quiet, the note beside them
        assert '<p class="f-tags"><span class="tag" data-verdict="holds">Holds</span><span class="strength" ' \
               'data-strength="solid"><span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>Solid</span>' \
               '<span class="tag quiet">Higher in treated</span><span class="note">for "no loss"; the rise is not a ' \
               "finding</span></p>" in one
        assert '<p class="f-claim"><span class="label">Claim checked</span> Cells are not lost</p>' in one
        assert '<div class="f-lede"><p>We found no loss (<strong class="key">4.6% and 4.3%</strong>). A second ' \
               'sentence, see <a href="#finding-2">Finding 2</a>.</p></div>' in one
        # the figure: the file's own bytes inside the page, a button that enlarges it, the slice named by Crop
        (data,) = embedded(one)
        assert data == open(os.path.join(root, "02-overlay", "map.overlay.figure.png"), "rb").read()
        assert '<button class="zoom" type="button" data-zoom="" data-title="Finding 1. Cells are kept after ' \
               'treatment"><span class="crop" style="--x0:0;--span:0.5;--ar:20/30"><img src="data:image/png;base64,' \
            in one and 'alt="Figure of finding 1: Cells are kept after treatment"' in one and \
            '<span class="hint">Click for the whole figure</span>' in one
        # a legend with a colour in front is a row of entries with a patch of that colour
        assert '<figcaption><span><i class="sw" style="--c:#22d3ee"></i>cyan = program 1 (A, B)</span><span>grey = ' \
               "everything else</span></figcaption>" in one
        assert '<details class="fold"><summary>Details</summary><div class="fold-body"><ul><li>Clusters agree: q = ' \
               "0.88.</li><li>Source table: <code>03-composition/m.composition.tsv</code>.</li></ul></div></details>" \
            in one
        assert one.index("f-tags") < one.index("f-claim") < one.index("f-lede") < one.index("<figure") < \
            one.index("Details")
        two = part("finding-2", "finding-3")
        assert '<figcaption class="legend">The treated samples are on the right.</figcaption>' in two and \
            '<span class="hint">Click to enlarge</span>' in two and "<details" not in two and \
            'class="crop"' not in two and len(embedded(two)) == 1
        # a finding without a figure is a finding; one whose figure is not there is shown without it
        three, four = part("finding-3", "finding-4"), part("finding-4", "look")
        assert "<img" not in three and "<img" not in four and '<span class="tag" data-verdict="new">Not in the ' \
            'study</span><span class="strength" data-strength="exploratory">' in three and \
            '<p class="f-tags"><span class="tag" data-verdict="unknown">Cannot be checked</span></p>' in four
        # ---- 5. look for yourself: the switcher, the table, more figures
        look = part("look", "limits")
        assert re.findall(r"<h3>([^<]+)</h3>", look) == ["One field per sample", "Programs that differ", "More figures"]
        sw = look[look.index("data-switcher"):look.index('<div class="widget">', look.index("data-switcher"))]
        # every set is in the page, the first one shown and the others hidden until the script shows them
        assert '<div data-switcher data-word-all="All of them" data-word-pair="Two side by side">' in look and \
            '<div class="sw-controls" data-controls hidden></div>' in sw
        assert re.findall(r'<div class="sw-set" data-set data-label="([^"]+)"( hidden)?>', sw) == [
            ("Program A", ""), ("Program B", " hidden")]
        assert re.findall(r'data-group="(\w+)"', sw) == ["Control", "Treated"] * 2
        # a unit is named by its file without the word of its group; the same unit has the same name in every set
        assert re.findall(r'data-unit="(\w+)"', sw) == ["s0", "s1", "s2", "s3"] * 2 and \
            'data-title="Treated · s2 · Program B"' in sw and "<figcaption>s3</figcaption>" in sw
        assert embedded(sw) == [open(os.path.join(root, "04-fields", f"{s}.panels", f"s{k}-{g}.png"), "rb").read()
                                for s in "ab" for k, g in enumerate(("control", "control", "treated", "treated"))]
        assert '<div class="sw-legend"><span><i class="sw" style="--c:#ff0000"></i>red = program A</span><span>grey ' \
               "= the rest</span></div>" in sw and '<div class="sw-legend"><span>one legend for the other set</span>' \
            in sw
        # the table: a real table, the chosen columns under their new names, sorted as asked, numbers marked
        tb = look[look.index("data-table"):look.index("More figures")]
        assert '<div class="tbl-tools" data-tools hidden></div>' in tb and '<table class="data" id="table-1">' in tb
        assert re.findall(r'<th scope="col" class="([^"]*)"( data-num)? aria-sort="(\w+)"><button type="button" '
                          r"disabled>([^<]+)</button></th>", tb) == [
            ("short", "", "none", "Region"), ("num short", " data-num", "descending", "Share")], tb[:900]
        cells = re.findall(r'<tr><td class="name">([^<]+)</td><td class="num" data-v="([^"]+)">([^<]+)</td></tr>', tb)
        assert len(cells) == 20 and cells[0] == ("roi 19", "0.19", "0.19") and cells[-1] == ("roi 0", "0", "0") and \
            "factor" not in tb, cells[:3]
        assert '<div class="tbl-cap"><p>Shares of the regions; names are drafts.</p><p>The whole table: <code>' \
               "toy-results/03-composition/m.composition.tsv</code> in the ZIP.</p></div>" in tb
        more = look[look.index("More figures"):]
        assert '<details class="fold" id="more-figure-1"><summary>Composition of the regions <span>Shares, not ' \
               "tests.</span></summary>" in more and '<details class="fold" id="more-figure-2"><summary>The map ' \
               "without its frame</summary>" in more and len(embedded(more)) == 2 and "m.composition.png" not in more
        # ---- 6 to 8. the limits, the next steps with a prompt to copy, the way to the record
        assert '<h2>What these results do not show</h2></div>\n<ul class="limits"><li><strong>Sample size.</strong> ' \
               "Two samples per group.</li><li><strong>Names.</strong> Drafts, not reviewed.</li></ul>" in \
            part("limits", "next")
        nxt = part("next")
        assert '<li><p class="settles"><small>Settles</small>whether the loss is real.</p>\n<div class="prompt"><code>' \
               'Repeat the test with one value per sample.</code><button class="copy" type="button" data-copy>Copy' \
               "</button></div>" in nxt
        assert '<p class="settles">A second step, with a longer prompt.</p>\n<div class="prompt"><code>Draw the map ' \
               "again\nwith &lt;all&gt; programs.</code>" in nxt
        assert '<p class="to-record"><a href="toy-record.html" data-keep-theme>Full record: every step, its files ' \
               'and commands</a><span class="files"> All the files are in <code>toy-results.zip</code>. The record ' \
               "page lies beside this page; keep the two files together.</span></p>" in nxt
        # every picture of page one: 1 overview, 2 findings, 8 to switch between, 2 more figures
        assert len(embedded(front)) == 13 == info["figures"] and info["summary_size"] is None
        # nothing of the record is on page one: no step, no command, no rule, no leftover section
        assert "rstep" not in front.split("</style>")[1].split("<script>")[0] and "All samples kept" not in front and \
            "Not verified" not in front and "The map shows the box" not in front

        # ---- the record page: the request, the Dataset, the rules, every step, the leftover section, the foot
        assert re.findall(r"<h2>(.*?)</h2>", record) == [
            "The request", "Dataset", "Rules applied", 'Steps <span class="out">(6)</span>', "Not verified",
            "About this page"]
        assert '<a class="back" href="toy-summary.html" data-keep-theme>Back to the summary</a>' in record and \
            '<p class="label kicker">Full record · Toy disease · toy tissue · spatial transcriptomics</p>' in record
        assert '<p class="meta">As the user wrote it, word for word.</p>\n<p class="said">Does the toy tissue' in record
        step = lambda n: record[record.index(f'id="step-{n}"'):record.index(f'id="step-{n + 1}"' if n < 6 else 'id="more-1"')]
        # a figure that page one shows is named at its step with the way to it, and is not in the page twice
        assert '<p class="fig-label">Figure 2.1. DAPI &amp; cell outlines<span class="path"><code>toy-results/02-overlay/' \
               'map.overlay.figure.png</code></span></p>\n<p class="meta">Shown on the summary page: <a href="' \
               'toy-summary.html#finding-1" data-keep-theme>Finding 1</a>.</p>' in step(2) and "<img" not in step(2)
        assert '<details class="plain"><summary>The caption file of this figure</summary><figcaption><h4>Toy map: ' \
               "dapi + cells</h4>" in step(2) and '<div class="note"><p>The map shows the box. Few molecules.</p></div>' \
            in step(2)
        assert 'href="toy-summary.html#overview" data-keep-theme>the overview</a>' in step(3) and \
            'href="toy-summary.html#finding-2" data-keep-theme>Finding 2</a>' in step(5) and \
            step(6).count("href=\"toy-summary.html#look\" data-keep-theme>the pictures under 'One field per "
                          "sample'</a>") == 8
        # a figure of a step that page one does not use is shown on the record
        (data,) = embedded(record)
        assert data == open(os.path.join(root, "04-fields", "a.windows.png"), "rb").read() and \
            info["record_figures"] == 1 and 'alt="Figure 6.9: a.windows.png"' in step(6)
        # tables, files and commands as before
        assert "the first 8 of 20 rows" in step(3) and '<details class="plain"><summary>All 6 files of this step' \
            "</summary>" in step(3) and '<details class="plain"><summary>Command</summary><pre class="wrap">python3 ' \
            "cartoagent_lite/composition.py" in step(3)
        assert "<li>All samples kept (the user's request).</li>" in record and "<li>The names are drafts.</li>" in record

        # ---- index.md: the words of page one in its order, then the record
        heads = re.findall(r"(?m)^## (.*)$", md)
        assert heads == ["Summary", "Introduction", "What shifts with treatment", "Findings", "Look for yourself",
                         "What these results do not show", "Next steps", "Rules applied", "Main figures", "Dataset",
                         "Contents", "1. What the Dataset holds", "2. DAPI & cell outlines",
                         "3. Factor composition of regions", "4. First run into plain", "5. Second run into plain",
                         "6. Fields of every sample", "Not verified"], heads
        assert re.findall(r"(?m)^### (.*)$", md[:md.index("## Rules applied")]) == [
            "The question", "The approach", "What follows", "Terms used on this page", "The request, as written",
            "1. Cells are kept after treatment", "2. One program is lower after treatment",
            "3. A new difference without a figure", "4. The staining claim", "One field per sample",
            "Programs that differ", "More figures"]
        assert "*Toy disease · toy tissue · spatial transcriptomics* A comparison of treated" in md and \
            "4 samples (2 control, 2 treated) · 1,200 genes" in md and "> Check the claims of Toy et al. <2026> & " \
            "show me." in md and "![Finding 1](<02-overlay/map.overlay.figure.png>)" in md and \
            'Tags: Holds; Solid (for "no loss"; the rise is not a finding); Higher in treated' in md and \
            "Claim checked: Cells are not lost" in md and "- Program A: 4 pictures (" in md and \
            "`03-composition/m.composition.tsv` (20 rows)" in md and "data:image" not in md
        assert "   ```\n   Draw the map again\n   with <all> programs.\n   ```" in md

        # ---- the ZIP: both pages, index.md, the log, the notes, the request, the list of files; then the steps
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            assert names[:7] == [f"toy-results/{n}" for n in ("toy-summary.html", "toy-record.html", "index.md",
                                                              SL.LOG_NAME, SL.NOTES_NAME, SL.REQUEST_NAME,
                                                              "MANIFEST.tsv")], names[:7]
            assert z.read("toy-results/toy-summary.html").decode("utf-8") == front and \
                z.read("toy-results/toy-record.html").decode("utf-8") == record and \
                z.read(f"toy-results/{SL.REQUEST_NAME}").decode("utf-8") == REQUEST
            rows = [r.split("\t") for r in z.read("toy-results/MANIFEST.tsv").decode("utf-8").splitlines()]
            listed = {r[0]: int(r[1]) for r in rows[1:] if r[4] == "yes"}
            assert sorted(listed) == sorted(n for n in names if n != "toy-results/MANIFEST.tsv") and \
                all(listed[n] == z.getinfo(n).file_size for n in listed)
            assert names.count(f"toy-results/{SL.REQUEST_NAME}") == 1 and "toy-results/index.html" not in names
            zmd = z.read("toy-results/index.md").decode("utf-8")
            for p in re.findall(r"!\[[^\]]*\]\(<([^>]+)>\)", zmd):         # every picture index.md shows is beside it
                assert f"toy-results/{p}" in names, p
        for path in re.findall(r"<code>(toy-results/[^<]+?[^/])</code>", front + record):
            assert path in names, path                           # every path a page names is a file of the ZIP
        # the request is not a file of a step, and the pages are those of report.py
        assert SL.REQUEST_NAME not in [f["path"] for f in R.plan_zip(root, SL.read_log(root, failed=None))["files"]]
        assert all(SL.is_page(n) for n in ("toy-summary.html", "toy-record.html", "toy-results.zip",
                                           "toy-compact.zip")) and not SL.is_page("toy-record.htm")
        assert SL.written_by_report(front_path) and SL.written_by_report(record_path)

        # ---- what is printed, and a second run: byte for byte the same
        first = [open(p, "rb").read() for p in (front_path, record_path, index_path, md_path, zip_path)]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            assert R.main([root, "--name", "toy"]) == 0
        lines = out.getvalue().splitlines()
        assert err.getvalue() == f"warning: {info['advice'][0]}\n", err.getvalue()
        assert lines[0].startswith(f"summary page: {front_path} (") and lines[0].endswith(", 13 figures inside)") and \
            lines[1].startswith(f"record page: {record_path} (") and lines[1].endswith(", 1 figure inside)") and \
            lines[2].startswith(f"full results: {zip_path} (") and lines[3] == f"also written: {index_path}, {md_path}" \
            and lines[4].startswith("Hand over the summary page and the ZIP, by these full paths."), lines
        assert [open(p, "rb").read() for p in (front_path, record_path, index_path, md_path, zip_path)] == first
        # a record page of that name that report.py did not write is never overwritten: one sentence
        write("mine-record.html", "<html>mine</html>")
        code, out, err = _report(root, "--name", "mine")
        assert code == 2 and err.startswith("error: The results folder already holds mine-record.html, which "
                                            "report.py did not write") and err.count("\n") == 1, err
        assert read(root, "mine-record.html") == "<html>mine</html>" and \
            not os.path.exists(os.path.join(root, "mine-summary.html"))
        os.remove(os.path.join(root, "mine-record.html"))
        # another name: both pages and the ZIP of the earlier name are removed
        code, out, err = _report(root, "--name", "later")
        assert code == 0 and sorted(n for n in os.listdir(root) if n.endswith((".html", ".zip"))) == [
            "index.html", "later-record.html", "later-results.zip", "later-summary.html"]
        # the home folder is written ~ in the request of the page and of the ZIP; the file on disk is as it was
        home = os.path.expanduser("~")
        write(SL.REQUEST_NAME, f"Use {home}/data/x.tsv please.\n")
        code, out, err = _report(root, "--name", "later")
        with zipfile.ZipFile(os.path.join(root, "later-results.zip")) as z:
            inside = z.read(f"later-results/{SL.REQUEST_NAME}").decode("utf-8")
        assert inside == "Use ~/data/x.tsv please.\n" and home not in read(root, "later-summary.html") and \
            home not in read(root, "later-record.html") and "Use ~/data/x.tsv please." in read(root, "later-summary.html")
        assert home in read(root, SL.REQUEST_NAME)
    finally:
        ROOT = saved


def check_the_advice():
    """What report.py advises (never a stop, nothing cut): a long answer, many findings, a long finding, a long
    headline, a missing part, no request, a title that reads like a file name; and a file the notes name that is
    missing, outside the results folder or cannot be read: the part is left off and the pages are written."""
    root = os.path.join(TMP, "advice", "results")
    global ROOT
    saved = ROOT
    try:
        make_new(root, request=False)
        path = os.path.join(root, SL.NOTES_NAME)

        def said(notes, request="x"):
            write(SL.NOTES_NAME, notes)
            n = R.read_notes(path)
            warned = []
            front = R.plan_front(root, n, warned)
            return R.advice(n, front, request) + warned

        # the notes as they are, with the request: only the figure that is not there
        assert said(NEW_NOTES) == ["finding 4: there is no file 09-none/missing.png in the results folder; the figure "
                                   "is left off the page."]
        # no request
        assert said(NEW_NOTES, None)[0] == (
            "there is no request.md in the results folder: save the user's request there, word for word, at the "
            "start of a session, so that the page can show what was asked.")
        # the limits of length are advice: 110 words of answer, 90 of a finding, 6 findings, 120 characters
        assert R.ANSWER_WORDS == 110 and R.FINDING_WORDS == 90 and R.FINDINGS_MANY == 6 and R.HEADLINE_CHARS == 120
        long_notes = ("# " + "A very long headline " * 7 + "\n\n" + "word " * 111 + "\n\n## Introduction\n### The question\nQ.\n\n"
                      "## Findings\n" + "".join(f"### Finding number {k} holds\n{'word ' * (91 if k == 2 else 5)}\n\n"
                                                for k in range(1, 8))
                      + "### t12-f96.abundance.png\nA heading that is a file name.\n\n"
                      "## Look for yourself\n### More figures\n- 03-composition/m.composition.png | abundance_programs\n"
                      "### Table: m.composition.tsv\nFile: 03-composition/m.composition.tsv\n"
                      "### Maps\nNot a part.\n\n## Next steps\n1. A step without its prompt.\n")
        got = said(long_notes)
        assert got == [
            "the headline is 146 characters long; keep it under 120 and move the rest into the 'Standfirst:' line.",
            "the answer at the top is 111 words long; about 110 or fewer read best. Move detail into the findings.",
            "the introduction has no '### The approach' and no '### What follows'.",
            "there are 8 findings; more than 6 are hard to take in. Join those that belong together, or move some to "
            "'### More figures'.",
            "the text of finding 2 is 91 words long; keep two to four sentences (about 90 words) and move the rest "
            "under '#### Details'.",
            "the heading of finding 8 ('t12-f96.abundance.png') reads like a file name; write a heading that states "
            "the result.",
            "the title 'abundance_programs' under 'More figures' reads like a file name; write what the figure shows "
            "('- <path> | <title> | <one line>').",
            "the title 'm.composition.tsv' under 'Look for yourself' reads like a file name; write what it shows.",
            "there is no '## Limits': say what the results do not show (sample size, what was not checked, names that "
            "are drafts).",
            "no next step has a 'Prompt:' line; give the prompt to paste under each step.",
            "'## Look for yourself' has a part 'Maps' that is none of '### Fields: <title>', '### Table: <title>' and "
            "'### More figures'; it is left off the page."], got
        # nothing is cut: the long answer and the eight findings are all on the page, and the run ends well
        code, out, err = _report(root, "--name", "long")
        front = read(root, "long-summary.html")
        assert code == 0 and front.count('<article class="finding"') == 8 and front.count("word ") >= 111 + 91 and \
            'class="long"' in front                             # a headline above 90 characters is set smaller
        assert err.splitlines()[:2] == ["warning: " + got[0], "warning: " + got[1]] and \
            "warning: there is no request.md in the results folder" in err and R.page_problems(front) == []
        # without findings, an introduction or next steps
        got = said("# A question?\n\nThe answer.\n\n## Findings\n\n## Limits\n- None.\n")
        assert got == [
            "there is no '## Introduction': a reader who was not in the session needs '### The question', '### The "
            "approach' and '### What follows'.",
            "'## Findings' holds no finding: write each as '### <a heading that states the result>' with two to four "
            "sentences.",
            "there is no '## Next steps': give the prompts the reader could paste next, each with what it would "
            "establish."], got
        assert said("## Findings\n### One finding\nText.\n")[:2] == [
            "notes.md has no headline: begin it with '# <the question that was asked>'.",
            "there is no answer under the headline: write one short paragraph before the first '## ' heading."]
        # files the notes name: missing, outside the results folder, not a picture, not a table, a column that is
        # not there; each is one sentence, the part is left off, and the rest of the page is written
        with open(os.path.join(TMP, "advice", "outside.png"), "wb") as fh:
            fh.write(open(os.path.join(root, "plain", "again.png"), "rb").read())
        write("05-odd/empty.tsv", "only a header\n")
        os.makedirs(os.path.join(root, "05-odd", "none.panels"))
        odd = ("# A question?\n\nThe answer.\n\n## Overview\nNo figure line.\n\n## Findings\n"
               "### Outside\nFigure: ../outside.png\nText.\n\n### Not a picture\nFigure: 03-composition/m.composition.tsv\n"
               "Text.\n\n### A crop that is none\nFigure: plain/again.png\nCrop: half\nText.\n\n"
               "## Look for yourself\n### Fields: Fields\nFolder: 04-fields/gone.panels | Gone\n"
               "Folder: 05-odd/none.panels | Empty\nFolder: ../ | Outside\nFolder: 04-fields/a.panels | Program A\n"
               "Legend[Program Z]: red = z\n### Fields: No folder\nGroups: a\n"
               "### Table: Rows\nFile: 05-odd/empty.tsv\n### Table: Gone\nFile: 05-odd/gone.tsv\n"
               "### Table: Columns\nFile: 03-composition/m.composition.tsv\nColumns: roi, nope=No\nSort: -missing\n"
               "### More figures\n- 09-none/x.png | A figure that is gone\n")
        warned = [w for w in said(odd) if not w.startswith("there is no '## ")]
        assert warned == [
            "'## Overview' names no figure (a line 'Figure: <path>'); it is left off the page.",
            "finding 1: ../outside.png is outside the results folder; the figure is left off the page.",
            "finding 2: 03-composition/m.composition.tsv is not a picture a page can show (PNG, JPEG or GIF); the "
            "figure is left off the page.",
            "finding 3: 'Crop: half' is not two numbers from 0 to 1, such as 0-0.55; the whole figure is shown.",
            "the switcher 'Fields': there is no folder 04-fields/gone.panels in the results folder; this set is left "
            "off.",
            "the switcher 'Fields': the folder 05-odd/none.panels holds no picture (PNG, JPEG or GIF); this set is "
            "left off.",
            "the switcher 'Fields': ../ is outside the results folder; this set is left off.",
            "the switcher 'Fields': 'Legend[Program Z]' names no set of this switcher; it is not shown.",
            "the switcher 'No folder' names no folder (a line 'Folder: <path> | <name>'); it is left off the page.",
            "the table 'Rows': 05-odd/empty.tsv cannot be read as a table (a .tsv or .csv file of up to 0.02 MB with "
            "a header and at least one row); the table is left off the page.",
            "the table 'Gone': there is no file 05-odd/gone.tsv in the results folder; the table is left off the "
            "page.",
            "the table 'Columns': 03-composition/m.composition.tsv has no column 'nope'; it is not shown.",
            "the table 'Columns': 'Sort: -missing' names no column of 03-composition/m.composition.tsv; the rows "
            "stay in the order of the file.",
            "'More figures', A figure that is gone: there is no file 09-none/x.png in the results folder; the "
            "figure is left off the page."], warned
        info = {}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            R.build(root, name="odd", report=info)
        front = read(root, "odd-summary.html")
        assert R.page_problems(front) == [] and set(warned) <= set(info["advice"])
        # what can be shown is shown: the third finding's figure whole, one set of the switcher, the table in the
        # order of its file with the one column that is there; nothing from outside the results folder is inside
        outside = base64.b64encode(open(os.path.join(TMP, "advice", "outside.png"), "rb").read()).decode()
        assert front.count('<article class="finding"') == 3 and 'class="crop"' not in front and \
            len(embedded(front)) == 1 + 4 and 'id="overview"' not in front
        assert outside in front and front.count(outside) == 1      # the same bytes, as the figure of finding 3 only
        assert re.findall(r'data-label="([^"]+)"', front) == ["Program A"] and \
            re.findall(r"<h3>([^<]+)</h3>", front[front.index('id="look"'):]) == ["Fields", "Columns"]
        assert re.findall(r'<th scope="col"[^>]*><button type="button" disabled>([^<]+)</button>', front) == ["roi"] and \
            front.index("<td class=\"name\">roi 0</td>") < front.index("<td class=\"name\">roi 19</td>")
    finally:
        ROOT = saved


def check_the_limit_of_each_page():
    """Both pages end under their limit whatever the figures weigh. On the summary page the figures of the
    findings stay the largest; the pictures to switch between are made small first and then left out, and the
    foot of the page says so. --record-mb sets the limit of the record page apart; the compact ZIP holds both
    pages, and the request."""
    root = os.path.join(TMP, "limits", "results")
    global ROOT
    saved, ROOT = ROOT, root
    try:
        SL.append(root, entry(1, "Grids", "01-grid", [
            _noise("01-grid/one.figure.png", (800, 600), 1), _noise("01-grid/two.figure.png", (800, 600), 2),
            write("01-grid/one.caption.md", "G.\n")]))
        SL.append(root, entry(2, "Fields", "02-fields", [
            _noise(f"02-fields/f.panels/s{k}-{'control' if k < 3 else 'treated'}.png", (500, 350), 10 + k)
            for k in range(6)]))
        SL.append(root, entry(3, "A figure only the record shows", "03-other", [
            _noise("03-other/other.figure.png", (800, 600), 3), write("03-other/other.caption.md", "O.\n")]))
        write(SL.NOTES_NAME, "# A question?\n\nThe answer.\n\n## Introduction\n### The question\nQ.\n### The approach\n"
              "A.\n### What follows\nF.\n\n## Findings\n### The first holds\nTags: Solid\nFigure: 01-grid/one.figure.png\n"
              "Text.\n\n### The second holds\nTags: Exploratory\nFigure: 01-grid/two.figure.png\nText.\n\n"
              "## Look for yourself\n### Fields: The fields\nFolder: 02-fields/f.panels | Fields\nGroups: control, treated\n\n"
              "## Limits\n- None.\n\n## Next steps\n1. More.\n   Prompt: Do more.\n")
        write(SL.REQUEST_NAME, "Is it so?\n")

        def built(max_mb, **more):
            info = {}
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                R.build(root, name="l", max_mb=max_mb, with_zip=False, report=info, **more)
            page = read(root, "l-summary.html")
            sides = [max(Image.open(io.BytesIO(base64.b64decode(b))).size)        # a PNG, or a JPEG made for the page
                     for b in re.findall(r'src="data:image/(?:png|jpeg);base64,([A-Za-z0-9+/=]+)"', page)]
            return page, info, sides

        page, info, sides = built(40)                       # room for all: every picture whole, nothing said
        assert info["advice"] == [] and info["summary_size"] is None and info["size"] is None
        assert sides == [800, 800] + [500] * 6 and "To keep this page under" not in page
        # without verdict tags the strength tags carry the colour, and the strip is of the findings
        assert '<span class="label">The findings, at a glance</span>' in page and \
            '<span class="strength filled" data-strength="solid">' in page and "data-verdict" not in \
            page.split("</style>")[1].split("<script>")[0], re.findall(r'<span class="strength[^>]*>', page)
        whole = os.path.getsize(os.path.join(root, "l-summary.html"))
        record_whole = os.path.getsize(os.path.join(root, "l-record.html"))
        seen = set()
        for share in (0.7, 0.4, 0.2, 0.1, 0.05):
            max_mb = whole * share / 1024 / 1024
            page, info, sides = built(max_mb, record_mb=40)
            how = info["summary_size"]
            assert os.path.getsize(os.path.join(root, "l-summary.html")) <= max_mb * 1024 * 1024, (share, how)
            assert how and how["results"] == 2 and how["working"] == 6 and R.page_problems(page) == []
            figures, fields = sides[:2 - len(how["dropped"])], sides[2 - len(how["dropped"]):]
            # the figures of the findings are never smaller than the pictures to switch between, and go last
            assert len(fields) in (0, 6) and (not fields or (len(figures) == 2 and min(figures) >= max(fields))), \
                (share, sides, how)
            assert not how["dropped"] or not fields
            foot = page[page.index('<p class="to-record">'):]
            assert f"To keep this page under {max_mb:g} MB, its figures are shown at up to {how['result_side']} " \
                   "pixels on the longer side" in foot and "The files themselves are in the results folder." in foot
            if fields:
                assert f", the pictures to switch between at up to {how['working_side']} pixels" in foot
            else:
                assert ", and the pictures to switch between are not shown" in foot and \
                    "These pictures are not shown, to keep this page under its size limit" in page and \
                    "data-switcher" not in page.split("</style>")[1].split("<script>")[0], (share, how, foot)
            # the record page has its own limit: untouched here. A picture that page one had to leave out is
            # shown at its step on the record page, which has the room
            record = read(root, "l-record.html")
            assert info["size"] is None, (share, info["size"])
            if fields:
                assert len(record.encode("utf-8")) == record_whole and "the pictures under 'The fields'" in record
            else:
                assert "the pictures under 'The fields'" not in record and info["record_figures"] == 1 + 6 + len(how["dropped"]), \
                    (share, info["record_figures"])
            seen.add((bool(fields), len(how["dropped"])))
        assert (True, 0) in seen and (False, 0) in seen, seen
        # the limit of the record page alone: the summary page is whole, the record page under its limit
        limit = record_whole * 0.5 / 1024 / 1024
        page, info, sides = built(40, record_mb=limit)
        assert info["summary_size"] is None and sides == [800, 800] + [500] * 6 and info["size"] and \
            os.path.getsize(os.path.join(root, "l-record.html")) <= limit * 1024 * 1024 and info["record_mb"] == limit
        assert f"would make this page larger than {limit:g} MB" in read(root, "l-record.html")
        # without --record-mb the limit of the record page is that of --max-mb; what is printed names each page
        code, out, err = _report(root, "--name", "l", "--max-mb", f"{whole * 0.4 / 1024 / 1024:.4f}", "--no-zip")
        assert code == 0 and err == "" and "note: at their usual size the figures would make the summary page larger " \
            "than" in out and "The foot of the page says so; --max-mb sets another limit." in out, out + err
        code, out, err = _report(root, "--name", "l", "--record-mb", f"{limit:.4f}", "--no-zip")
        assert code == 0 and "would make the record page larger than" in out and "summary page larger" not in out, out
        # the compact ZIP: both pages with its own paths, the notes and the request; no single panel of the switcher
        code, out, err = _report(root, "--name", "l", "--compact", "--compact-mb", "0.2")
        assert code == 0 and err == "", err
        with zipfile.ZipFile(os.path.join(root, "l-compact.zip")) as z:
            names = z.namelist()
            lean = z.read("l-compact/l-summary.html").decode("utf-8")
            lean_record = z.read("l-compact/l-record.html").decode("utf-8")
            assert z.read(f"l-compact/{SL.REQUEST_NAME}").decode("utf-8") == "Is it so?\n"
        assert names[:7] == [f"l-compact/{n}" for n in ("l-summary.html", "l-record.html", "index.md", SL.LOG_NAME,
                                                        SL.NOTES_NAME, SL.REQUEST_NAME, "MANIFEST.tsv")], names[:7]
        assert R.page_problems(lean) == [] and R.page_problems(lean_record) == [] and \
            embedded(lean) == embedded(read(root, "l-summary.html")) and "<code>l-compact.zip</code>" in lean and \
            'href="l-record.html"' in lean and 'href="l-summary.html"' in lean_record
        assert not any("/f.panels/" in n for n in names) and "l-compact/01-grid/one.caption.md" in names, names
        with zipfile.ZipFile(os.path.join(root, "l-results.zip")) as z:
            full = z.namelist()
        assert full[:7] == [n.replace("l-compact/", "l-results/") for n in names[:7]] and \
            sum("/f.panels/" in n for n in full) == 6
    finally:
        ROOT = saved


CHECKS = [check_markdown, check_page, check_zip, check_names_and_large_files, check_notes_failed_runs_and_titles,
          check_options_and_stops, check_what_the_review_found, check_a_failed_run_without_step,
          check_a_session_of_many_figures, check_the_size_limit_holds, check_a_step_without_a_mark_keeps_its_size,
          check_a_figure_too_large_is_shown_as_its_preview, check_the_page_uses_its_room, check_the_compact_zip,
          check_the_panel_script_and_the_page, check_rules_applied, check_the_notes_of_today,
          check_the_two_pages, check_the_advice, check_the_limit_of_each_page]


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
