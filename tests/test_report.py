#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order). Transform: author. See
#   PROVENANCE.tsv.
"""report.py: the page of the results in order (index.html, index.md), from a log and files made here.

Checked: the steps in order with a contents list, the picture inside the page, the caption as HTML under it, the
first rows of a small table, a large table only listed, the printed text of a step, the notes of the agent, a
file written again by a later step, smaller previews above the size limit, nothing fetched from the network, the
same bytes on a second run, and the small Markdown converter. No network, no punkst.

Run: python3 tests/test_report.py
"""

import base64
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile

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
    page_path, md_path = R.build(ROOT)
    page = open(page_path, encoding="utf-8").read()
    assert os.path.basename(page_path) == "index.html" and os.path.dirname(page_path) == ROOT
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
        assert f'Figure {n}.1 <code>{rel}</code>' in step[n]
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
    assert "long 3" not in three and "<code>03-composition/m.long.tsv</code> <span>table, " in three
    assert "<code>03-composition/m.composition.pdf</code> <span>figure, 4 B</span>" in three
    # a figure's legend table is not shown as a table: it is in the list of files
    assert "the first 2 of 2 rows" not in two and "<td>cell boundaries</td>" not in two
    assert "<code>02-overlay/map.overlay.legend.tsv</code> <span>table, " in two
    assert R._is_legend("map.factors.legend.tsv") and not R._is_legend("legend.counts.tsv")
    # a caption whose first line repeats the step's title is shown without that line
    assert R._without_title("# DAPI & cell outlines\n\nThe box.\n", "DAPI & cell outlines") == "The box."
    assert R._without_title("**Dapi &  cell outlines.**\nThe box.", "DAPI & cell outlines") == "The box."
    assert R._without_title("# Toy map\n\nThe box.", "DAPI & cell outlines") == "# Toy map\n\nThe box."
    assert R._without_title("One line only", None) == "One line only"
    assert "<code>02-overlay/map.overlay.png</code> <span>figure, " in two
    # a step that prints, the command in a block that opens on a click, the notes
    one = step[1]
    assert "<pre>model  K\nt12-f48  48\nline 0\n" in one and "line 57" in one and "line 58\n" not in one and \
        "… 22 more lines in the file" in one, one[:600]
    assert "<code>datasets.py show</code> · 2026-12-02 10:01 · files in <code>01-dataset/</code>" in one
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
    # a second run writes the same bytes
    first = [open(p, "rb").read() for p in (page_path, md_path)]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = R.main([ROOT])
    assert code == 0 and err.getvalue() == "" and out.getvalue().split() == [str(page_path), str(md_path)]
    assert [open(p, "rb").read() for p in (page_path, md_path)] == first
    assert sorted(n for n in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, n))) == [
        "index.html", "index.md", SL.NOTES_NAME, SL.LOG_NAME]
    assert len(SL.read_log(ROOT)) == 5                        # the report is not a step


def check_options_and_stops():
    # --title wins over the notes; a notes file elsewhere; a step whose file is gone
    other = os.path.join(TMP, "other-notes.md")
    with open(other, "w", encoding="utf-8") as fh:
        fh.write("Only a summary.\n")
    os.remove(os.path.join(ROOT, "03-composition", "m.composition.png"))
    r = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "cartoagent_lite", "report.py"), ROOT, "--title",
                        "Another <title>", "--notes", other], capture_output=True, text=True)
    assert r.returncode == 0 and r.stderr == "", r.stderr
    assert r.stdout.split() == [os.path.join(ROOT, "index.html"), os.path.join(ROOT, "index.md")], r.stdout
    page = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    assert "<h1>Another &lt;title&gt;</h1>" in page and "<p>Only a summary.</p>" in page and "Not verified" not in page
    assert len(embedded(page)) == 2 and "m.composition.png</code> <span>figure, no longer there</span>" in page
    assert "Composition of 2 regions." in page                 # the caption without its figure is still shown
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


CHECKS = [check_markdown, check_page, check_options_and_stops]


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
