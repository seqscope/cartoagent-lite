#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order: one local page built from the
#   log of the runs). Transform: author. See PROVENANCE.tsv.
"""report — the two files to hand over at the end of a session: one page to view and one ZIP of everything.

    python3 cartoagent_lite/report.py results [--name NAME] [--title TEXT] [--notes FILE] [--max-mb N]
                                              [--no-zip] [--large-mb N] [--include-large]
                                              [--compact] [--compact-mb N]

It reads results.log.jsonl in the results folder (session_log writes one line there per run of a lite script) and
writes into that folder:

    <name>-summary.html   the page to view. One file that holds everything it shows: the title, the summary, a
                 list of the main figures (links to the result steps), the Datasets (folded when there are more
                 than three), a contents list, then every step in the order of its number with its title, what
                 was run, the note on what it found, each figure once (inside the file as a data address, so the
                 page can be downloaded and opened anywhere), the text of the figure's caption file under it,
                 the first rows of each small table with the number of rows, the printed text of a step that
                 only prints, and the command lines in a block that opens on a click. A working step is shown
                 folded. A main figure wider than the text is shown as wide as the window. Light and dark mode. The page loads nothing
                 from the network and runs no script. It has no link to a file: a file is named by its path
                 inside the ZIP, as plain text. The only links lead to a place on the page or to an https://
                 address that a caption or the notes give.
    <name>-results.zip    all the results. One top folder <name>-results/ with the page, index.md, notes.md,
                 results.log.jsonl, MANIFEST.tsv (every file with its size and step, and the files left out)
                 and the step folders in order.
    <name>-compact.zip    only with --compact: a small ZIP to share or to host (see "The compact ZIP" below).
    index.html   the same page as <name>-summary.html, kept under the old name. It is not in the ZIP.
    index.md     the same content as Markdown, with the figures as links to the files beside it.

index.html and index.md are written only when the results folder has no file of that name that this script did
not write: a file of the user's or of a script is left as it is (a warning says so) and goes into the ZIP.

<name> is --name, or the name of the results folder (with the folder above it when the folder is called
"results" or the like) and the date and minute of the first step (kidney-20261203-1405). Two sessions get the
same name only when their folders have the same name and their first steps began in the same minute; --name
then sets another. A file of that name that this script did not write is never overwritten: it stops instead.

Steps. The lines of the log with one step number are one step: a run without --step into the numbered folder of
a step is that step again (session_log gives it the step's number; in a log written before it did, such a run
has a number of its own and is put with the step that owns the folder, and a note written for that number is
shown with the step). A run that session_log made a step of its own although its files lie in the folder of
another step (its line says "in_folder_of") stays a step of its own. A step is a result, working material, or
neither: the mark of the log (--role); without one, a step whose figure has a caption file is a result, and a
step with pictures that a script of the agent's own made without a caption is working material. A figure's label
is the title of its step (for a step of several pictures: for its one figure.png, the others by file name), with
the path in small text.

Each figure once. Other forms of a figure are named in the step's list of files and not shown: <x>.png beside
<x>.figure.png, a preview (<x>_preview.png or <x>-preview.jpg beside <x>.png), and the single panels of a
comparison (the pictures in out/ or panels/ beside figure.png).

Sizes. The page ends under --max-mb (default 20) and uses the room it has. A picture with a side above 2000
pixels, or a file above 1.5 MB, goes into the page reduced at first; the full picture is in the ZIP. When the
page would be above the limit: the main figures (the figures of result steps, and those of steps without a mark, which the page shows
open) stay at 2000 and then 1400 or 1200 pixels while working pictures (those of working steps, and the pictures
beside the figure of a result step) are made smaller step by step (SIZE_LEVELS) and are then only named; after
that the main figures go to 1200, 1000, 850 and 700 pixels; if the page is still too large, the figures at the
end are named and not shown. Then the room that is left under the limit is given out: each main
figure that is shown reduced is made as large as its share of the room allows, up to its own size (the file
itself when it fits) and up to 6000 pixels on the longer side (MAIN_SIDE); what is still left goes to the
working pictures, up to 2000 pixels. So the page of a session with many figures ends close to the limit. One
note at the top of the page says what was done (no line under each figure). At most 30 pictures of one step
are shown; the others are listed.

A figure too large for the page. A picture above 100 million pixels (10,000 x 10,000), or a file above 1.5 MB
that cannot be read to make it smaller (also: without the Python package Pillow), cannot be put into the page.
When the step holds another form of it (its preview, or the picture without its frame), the largest such form
that can be read is shown in its place, and one line under it says what is shown, that the full picture is in
the ZIP, and its size in pixels. Without such a form the figure is named under its number with where the file
is, and the top of the page counts such figures.

Datasets. The Datasets of a step are those the log names, those in the command lines, and, for a step with
pictures, the catalog addresses in its caption, settings and short text files. When the page has result steps,
the list under the summary holds the Datasets of the result steps, and those named only in other steps
(candidates, overviews, screens) follow in a fold of their own.

A script that is not handed over. When the command of a step ran a script that is not one of cartoagent-lite and
no file of that name is in the ZIP (it lay in a working folder or outside the results folder), a warning is
printed, and one note at the top of the page names the script and its steps.

Words for the agent. An HTML comment (<!-- ... -->) in a caption or a text file of a step is not shown.

What the ZIP leaves out, unless --include-large is given: a file above --large-mb (default 50), and every file
inside a folder named work, tiles, tmp, cache or punkst (downloaded tiles and the working files of punkst). A
link to a file or a folder is always left out. They are named in MANIFEST.tsv and on the page; a figure of such a
folder that the page shows is marked "in the results folder only, not in the ZIP". Working files given to the
scripts with --work outside the results folder are never in the ZIP. A file dated before 1980 goes in with the
date 1980-01-01 (the earliest a ZIP holds).

The compact ZIP. With --compact, <name>-compact.zip is written beside the full ZIP, for sharing and hosting. Under
the top folder <name>-compact/ it holds the page, index.md, the notes, the log, MANIFEST.tsv, and every file of
the full ZIP except: the single panels of a figure (the pictures in out/ or panels/ beside figure.png), and every
file above --compact-mb (default 1.5) that is not a preview picture. So a large full-size figure is left out
while its preview is in. Tables, captions, settings and spec files are as a rule small enough to be in; one above
the size is left out like any other file. Its MANIFEST.tsv lists what was left out, with the size, the reason and
the file's path inside the full ZIP. Its page is written for it: a path is the file's place inside the
compact ZIP, and a file that is not inside is marked, with the name of the full ZIP that holds it. Without
--compact, a compact ZIP that an earlier run wrote is removed (its page would be an older one). The summary page
itself is the same with and without --compact (at the default --compact-mb).

The home folder. The page, index.md and the copies of the log and the notes in the ZIP write the user's home
folder as ~ and a script's full path as cartoagent_lite/<name>.py, so the two files handed over do not carry the
user's folder names. The log on disk is not changed, and the files of the steps are as the scripts wrote them.

File names. A file keeps its name, unless a file of its step folder has the same name as a file elsewhere in the
session: then, inside the ZIP, every file of that step folder gets the folder's name in front (02-overlay/map.png
becomes 02-overlay/02-overlay.map.png), so that no two files of a session download under one name. The files on
disk are not renamed, so a script that is given a path still finds it. MANIFEST.tsv gives both names.

The script only lays out. The words of judgement are the agent's: they are read from a notes file
(default <results folder>/notes.md), which is plain Markdown:

    # A title for the page            (optional; --title wins)

    The overall summary: any text before the first "## " heading.

    ## Step 2
    What step 2 shows, in a few sentences.

    ## Rules applied
    - A rule, where it came from (the user's request, a default, or always kept), and how many Datasets it
      left out.

    ## Not verified
    Any other "## " heading is shown at the end of the page with its text.

Rules applied. The section "## Rules applied" of the notes is shown as a block of its own directly under the
summary and above the list of the main figures, also in index.md. It is a short list: each rule that decided
which Datasets were used, where it came from, and how many Datasets it left out. A rule is of one of three
kinds: the user's request (what the user stated, also when it says the same as a default), a default (it applied
because the user said nothing, and the user can state another), or always kept (a comparison is not sound
without it, and it cannot be changed). The heading may also read "Rules" or "Applied rules", and may have more
than two "#" signs; the text runs to the next "## " heading. When the notes have no such section, or nothing
under it, and step folders hold a table rules_applied.tsv (the survey writes one), the block shows these tables
instead and says so. Such a table says where each value was set, so a rule that the user stated with the value
of a default reads as a default in it. When the log holds a run of catalog_survey.py or platform_panels.py and
the notes have no such list, one printed line says that it is missing and what belongs in it; the page is
written all the same.

A "## Step N" note for a step that the log does not have is shown at the end of the page under a heading that
says so, and a warning is printed. The script prints which steps have no note (also when none has one). A run that
failed after writing files is not a step: it is listed at the end of the page under "Runs that failed". The files
of a run without --step that failed lie among the others: the page names them, MANIFEST.tsv marks them, and a
file of a step that such a run wrote again is not shown at the step.

Run it again after a new step or a change of the notes: the files are written anew, and a second run without
changes writes the same page.

A file that a later step wrote again (two runs into one folder that is not the folder of a step) is shown at
the later step only.
"""

import argparse
import base64
import csv
import gzip
import html
import html.parser
import io
import os
import re
import sys
import time
import warnings
import zipfile
from pathlib import Path

if __package__ in (None, ""):  # direct script invocation: put the cartoagent-lite folder on sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cartoagent_lite import session_log as SL  # noqa: E402

MAX_MB = 20.0                        # the page is kept under this size
FIGURE_SIDE = 2000                   # a picture with a longer side above this many pixels is reduced for the page
FIGURE_BYTES = 1_500_000             # a picture file above this size is written again for the page
PIXELS_CAP = 100_000_000             # a picture above this many pixels (10,000 x 10,000) is named, not shown
LARGE_MB = 50.0                      # a file above this size is left out of the ZIP (unless --include-large)
COMPACT_MB = 1.5                     # a file above this size is left out of the compact ZIP (--compact)
COMPACT_END = "-compact.zip"         # --compact writes <session name>-compact.zip beside the full ZIP
STAND_INS = ("a preview", "the bare picture")   # forms of a figure that can be shown in its place
WIDE_PX = 1000                       # a main figure wider than this may be shown wider than the text of the page
MAIN_SIDE = 6000                     # a main figure is shown at up to this many pixels when the page has room
GROW_STEP = 25                       # the search for a larger picture stops within one part in this many
WORK_FOLDERS = ("work", "tiles", "tmp", "cache", "punkst")   # folders of working files, left out of the ZIP
EVERYDAY_NAMES = ("results", "result", "out", "output", "outputs", "local")
MANIFEST_NAME = "MANIFEST.tsv"
MARK = SL.REPORT_MARK                # in the page's head, at the end of index.md and the ZIP's comment
TABLE_BYTES = 2_000_000              # a larger table is listed with its path, not shown
TABLE_ROWS, TABLE_COLS, CELL_CHARS = 8, 12, 60
TABLES_SHOWN = 4                     # per step; the others are listed
FIGURES_SHOWN = 30                   # per step; the others are listed
TEXT_LINES = 60                      # of a printed text
MARKDOWN_BYTES = 40_000              # a larger Markdown file of a step is listed, not shown
SHOWN_AS_PICTURE = (".png", ".jpg", ".jpeg", ".gif")
# When the page would be above --max-mb, these are tried in turn: (the longer side of a result figure, the longer
# side of a working picture; 0: working pictures are named, not shown). After the last one, result figures are
# taken off the page from the last step backwards until the page fits.
# A working picture below 600 pixels loses the axis numbers of an overview, so result figures go down to 1200
# pixels first; 500 and 400 come only after that.
SIZE_LEVELS = ((FIGURE_SIDE, 900), (FIGURE_SIDE, 700), (1400, 700), (1400, 600), (1200, 600), (1400, 500),
               (1200, 500), (1400, 400), (1200, 400), (1400, 0), (1200, 0), (1000, 0), (850, 0), (700, 0))
PAGE_MARGIN = 20_000                 # bytes kept free for the words that say what was made smaller
PARTS_FOLDERS = ("out", "panels")    # pictures in such a folder beside figure.png are the panels of that figure
# What a step of a script is, for a log written before session_log kept the mark (--role)
OLD_ROLES = {("platform_panels.py", "overview"): "working", ("platform_panels.py", "draw"): "result"}
SCAN_BYTES = 1_000_000               # a larger settings or caption file is not read for its Datasets
LEFT_OUT = "left out to keep this page under its size limit"
RULES_HEAD = "Rules applied"         # the section of the notes that is shown directly under the summary
RULES_TABLE = "rules_applied.tsv"    # a step's own table of its rules, shown when the notes have no such section
RULES_SCRIPTS = ("catalog_survey.py", "platform_panels.py")   # a session with one of these chose among Datasets
RULES_KINDS = "the user's request, a default, or always kept"    # the three kinds of rule, as the texts name them
# a heading of the notes that holds the list: "Rules applied", "Applied rules", "Rules", with words after the first two
RULES_HEADING = re.compile(r"(?:the\s+)?(?:rules\s+applied\b|applied\s+rules\b|rules\s*:?\s*$)", re.I)
# where the notes are cut: every "## " heading, and a heading of 3 to 6 "#" only when it holds the list of the rules
NOTES_HEADING = re.compile(r"(?mi)^(?:##|#{3,6}(?=[ \t]+(?:the[ \t]+)?(?:rules[ \t]+applied\b|applied[ \t]+rules\b|"
                           r"rules[ \t]*:?[ \t]*$)))[ \t]+(.+?)[ \t]*$")
RULES_ROWS, RULES_CELL = 60, 300     # rows of such a table that are shown; the longest text of one cell


class ReportError(ValueError):
    pass


# ------------------------------------------------------------------------------------- Markdown to HTML (small)

_INLINE = re.compile(r"(`+)(.+?)\1|\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])"
                     r"|\[([^\]\n]+)\]\(([^)\s]+)\)")


def inline_html(text):
    """Code, bold, italic (asterisks only: an underscore is left alone) and links; everything else is escaped."""
    out, pos = [], 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        if m.group(1):
            out.append(f"<code>{html.escape(m.group(2).strip(), quote=False)}</code>")
        elif m.group(3) is not None:
            out.append(f"<strong>{inline_html(m.group(3))}</strong>")
        elif m.group(4) is not None:
            out.append(f"<em>{inline_html(m.group(4))}</em>")
        else:
            url = m.group(6)
            if re.match(r"^(https://|#)", url):
                out.append(f'<a href="{html.escape(url)}" rel="noreferrer">{inline_html(m.group(5))}</a>')
            else:                    # a path (or an address that is not https): shown as text, not linked
                out.append(f"{inline_html(m.group(5))} (<code>{html.escape(url, quote=False)}</code>)")
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def _cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


_RULE = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")
_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def markdown_html(text, top=3):
    """Simple Markdown as HTML: paragraphs, headings (the first level becomes <h{top}>), lists (also nested),
    bold, italic, code, code blocks, quotes and tables. Raw HTML in the text is shown as text."""
    lines = text.replace("\r\n", "\n").expandtabs(4).split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        fence = re.match(r"^\s*(```+|~~~+)", line)
        if fence:
            body, i = [], i + 1
            while i < n and not lines[i].strip().startswith(fence.group(1)[:3]):
                body.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(body), quote=False) + "</code></pre>")
            continue
        head = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if head:
            level = min(6, top + len(head.group(1)) - 1)
            out.append(f"<h{level}>{inline_html(head.group(2))}</h{level}>")
            i += 1
            continue
        if "|" in line and i + 1 < n and "-" in lines[i + 1] and _RULE.match(lines[i + 1]):
            header, rows, i = _cells(line), [], i + 2
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(_cells(lines[i]))
                i += 1
            out.append(table_html(header, rows))
            continue
        if line.lstrip().startswith(">"):
            body = []
            while i < n and lines[i].lstrip().startswith(">"):
                body.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + markdown_html("\n".join(body), top) + "</blockquote>")
            continue
        if _ITEM.match(line):
            block = []
            while i < n and (_ITEM.match(lines[i]) or (lines[i].startswith(" ") and lines[i].strip())
                             or (not lines[i].strip() and i + 1 < n and
                                 (_ITEM.match(lines[i + 1]) or lines[i + 1].startswith("  ")) and
                                 lines[i + 1].strip())):
                block.append(lines[i])
                i += 1
            out.append(_list_html(block))
            continue
        para = []
        while i < n and lines[i].strip() and not re.match(r"^\s*(```|~~~|#{1,6}\s|>)", lines[i]) \
                and not _ITEM.match(lines[i]) \
                and not ("|" in lines[i] and i + 1 < n and "-" in lines[i + 1] and _RULE.match(lines[i + 1])):
            para.append(lines[i].strip())
            i += 1
        if not para:                                 # a line no rule above took: never loop on it
            para, i = [lines[i].strip()], i + 1
        out.append("<p>" + inline_html(" ".join(para)) + "</p>")
    return "\n".join(out)


_SETTINGS_HEAD = re.compile(r"^#{1,6}[ \t]+Settings[ \t]*#*[ \t]*$", re.M | re.I)


def caption_html(text, top=4):
    """A caption as HTML. What follows a heading "Settings" (colours, radii, addresses: the details a reader
    rarely needs) is folded under that word; the part above it stays open."""
    m = _SETTINGS_HEAD.search(text)
    if not m:
        return markdown_html(text, top=top)
    above, below = text[:m.start()], text[m.end():]
    return (markdown_html(above, top=top) if above.strip() else "") + \
        ("<details><summary>Settings</summary>" + markdown_html(below, top=top) + "</details>"
         if below.strip() else "")


def _list_html(block):
    """A list from its lines; a deeper indent starts a list inside the item above."""
    items, base = [], None
    for line in block:
        m = _ITEM.match(line)
        if m and (base is None or len(m.group(1)) <= base):
            if base is None:
                base = len(m.group(1))
                ordered = m.group(2)[0].isdigit()
            items.append([m.group(3), []])
        elif items and line.strip():
            items[-1][1].append(line)
    tag = "ol" if ordered else "ul"
    parts = [f"<{tag}>"]
    for text, more in items:
        words = [text]
        while more and not _ITEM.match(more[0]):
            words.append(more.pop(0).strip())
        inner = _list_html(more) if more and any(_ITEM.match(x) for x in more) else ""
        parts.append(f"<li>{inline_html(' '.join(words))}{inner}</li>")
    parts.append(f"</{tag}>")
    return "".join(parts)


def table_html(header, rows, markdown=True):
    cell = inline_html if markdown else (lambda t: html.escape(t, quote=False))
    parts = ['<div class="scroll"><table><thead><tr>' if markdown else
             '<div class="scroll"><table class="data"><thead><tr>']
    parts += [f"<th>{cell(c)}</th>" for c in header]
    parts.append("</tr></thead><tbody>")
    for r in rows:
        parts.append("<tr>" + "".join(f"<td>{cell(c)}</td>" for c in r) + "</tr>")
    parts.append("</tbody></table></div>")
    return "".join(parts)


# --------------------------------------------------------------------------------------------------- the content


def read_notes(path):
    """The notes file: {'title', 'summary', 'rules', 'rules_head', 'steps': {number: text}, 'more': [(heading,
    text)]}. 'rules' is the text under the heading "Rules applied" ("" when there is none, or nothing under it);
    'rules_head' is that heading as written (None when the notes have none). The heading may also read "Rules" or
    "Applied rules" and may have three to six "#"; its text runs to the next "## " heading. build() adds
    'rules_tables' (rules_tables) when the notes have no such text."""
    notes = {"title": None, "summary": "", "rules": "", "rules_head": None, "steps": {}, "more": []}
    if not path or not Path(path).is_file():
        return notes
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    parts = NOTES_HEADING.split(text)
    lead = parts[0]
    m = re.match(r"\s*#[ \t]+(.+?)[ \t]*\n", lead + "\n")
    if m:
        notes["title"] = m.group(1).strip()
        lead = (lead + "\n")[m.end():]
    notes["summary"] = lead.strip()
    for heading, body in zip(parts[1::2], parts[2::2]):
        step = re.match(r"^step\s+0*(\d+)\b", heading.strip(), re.I)
        if step:
            n = int(step.group(1))
            notes["steps"][n] = (notes["steps"].get(n, "") + "\n\n" + body.strip()).strip()
        elif RULES_HEADING.match(heading.strip()):
            notes["rules_head"] = notes["rules_head"] or heading.strip()
            notes["rules"] = (notes["rules"] + "\n\n" + body.strip()).strip()
        else:
            notes["more"].append((heading.strip(), body.strip()))
    return notes


def read_table(path):
    """(header, first rows, number of rows, number of columns) of a small tab- or comma-separated table, or None
    when it is large, of another format, or cannot be read."""
    p = Path(path)
    name = p.name.lower()
    if not name.endswith((".tsv", ".csv", ".tsv.gz", ".csv.gz")) or p.stat().st_size > TABLE_BYTES:
        return None
    try:
        raw = gzip.open(p, "rt", encoding="utf-8", newline="") if name.endswith(".gz") else \
            open(p, encoding="utf-8", newline="")
        with raw as fh:
            delim = "," if ".csv" in name else "\t"
            rows = [r for r in csv.reader((ln for ln in fh if not ln.startswith("##")), delimiter=delim,
                                          quoting=csv.QUOTE_MINIMAL if delim == "," else csv.QUOTE_NONE)]
    except (OSError, UnicodeDecodeError, csv.Error, EOFError):
        return None
    rows = [r for r in rows if r]
    if not rows:
        return None
    header, body = rows[0], rows[1:]

    def short(c):
        c = str(c)
        return c if len(c) <= CELL_CHARS else c[:CELL_CHARS - 1] + "…"
    return ([short(c) for c in header[:TABLE_COLS]], [[short(c) for c in r[:TABLE_COLS]] for r in body[:TABLE_ROWS]],
            len(body), len(header))


def rules_tables(root, entries):
    """The tables rules_applied.tsv of the steps, in the order of the steps: [{'step', 'path' (from the results
    folder), 'header', 'rows' (at most RULES_ROWS), 'more' (rows not shown)}]. Looked for among the files the log
    lists for a step and directly in the step's folder. A table that is empty or cannot be read is passed over."""
    root, found, seen = Path(root), [], set()
    for e in merge_steps(entries):
        folder = str(e.get("folder") or "")
        paths = [f["path"] for f in e.get("files", []) if f["path"].rsplit("/", 1)[-1] == RULES_TABLE]
        if folder not in ("", "."):
            paths.append(f"{folder}/{RULES_TABLE}")
        for path in paths:
            if path in seen or not (root / path).is_file():
                continue
            seen.add(path)
            try:
                with open(root / path, encoding="utf-8", newline="") as fh:
                    rows = [r for r in csv.reader((ln for ln in fh if not ln.startswith("##")), delimiter="\t",
                                                  quoting=csv.QUOTE_NONE) if any(c.strip() for c in r)]
            except (OSError, UnicodeDecodeError, csv.Error):
                continue
            if len(rows) < 2:
                continue

            def short(c):
                c = str(c).strip()
                return c if len(c) <= RULES_CELL else c[:RULES_CELL - 1] + "…"
            width = len(rows[0])
            body = [[short(c) for c in (r + [""] * width)[:width]] for r in rows[1:]]
            found.append({"step": e["step"], "path": path, "header": [short(c).lstrip("#").strip() for c in rows[0]],
                          "rows": body[:RULES_ROWS], "more": max(0, len(body) - RULES_ROWS)})
    return found


def rules_scripts(entries):
    """The scripts among RULES_SCRIPTS that the session ran: after one of them the notes should say which rules
    decided the Datasets."""
    ran = {run.get("script") for e in entries for run in (e.get("runs") or [e])}
    return [s for s in RULES_SCRIPTS if s in ran]


RULES_TABLE_NOTE = ("A table says where each value was set. A rule that the user stated with the value of a default "
                    "reads as a default in it.")


def _rules_lead(tables):
    """The sentence above the tables of rules that stand in for the list of the notes, without the path of one
    table: (the sentence up to the path, True when it is one table)."""
    if len(tables) == 1:
        return f"The notes hold no list of the rules. This is the table that step {tables[0]['step']} wrote itself", True
    numbers = sorted({t["step"] for t in tables})
    return ("The notes hold no list of the rules. These are the tables that step"
            + (f"s {_step_list(numbers)} wrote themselves." if len(numbers) > 1 else f" {numbers[0]} wrote itself.")), False


def _rules_from(t, names=None, top=None):
    """Where a table of rules is, in words: its step and its path (inside the ZIP when `names` is given)."""
    path = (names or {}).get(t["path"], t["path"])
    return t["step"], (f"{top}/{path}" if top and names is not None else path)


def _size(n):
    return f"{n} B" if n < 1024 else f"{n / 1024:.0f} kB" if n < 1024 ** 2 else f"{n / 1024 ** 2:.1f} MB"


def _caption_key(name):
    return name[:-len(".caption.md")] if name.lower().endswith(".caption.md") else None


def _figure_stem(name):
    stem = name.rsplit(".", 1)[0]
    return stem[:-len(".figure")] if stem.endswith(".figure") else stem


def _is_legend(name):
    """True for the legend table of a figure (<name>.legend.tsv, as maps.py and overlay.py write it)."""
    return name.lower().rsplit(".", 1)[0].endswith(".legend")


def _plain_line(line):
    return re.sub(r"[\s*_`]+", " ", line.strip().lstrip("#")).strip().rstrip(".").lower()


def _without_title(text, title):
    """A caption's text without its first line when that line says what the step's title already says (the title
    stands above the figure, so the page would show it twice)."""
    text = text.strip()
    lines = text.splitlines()
    if title and lines and _plain_line(lines[0]) == _plain_line(str(title)):
        return "\n".join(lines[1:]).strip()
    return text


def settle(lines):
    """The lines of a log with the step number each belongs to. A run without --step into the numbered folder of
    an earlier step is that step again: session_log gives it the step's number itself; in a log written before
    it did, such a line carries a number of its own, and here it gets the number of the step that owns the folder
    ('was' keeps the number it had). Lines of runs that failed are left as they are."""
    heads = {}
    for e in lines:
        folder = str(e.get("folder") or "")
        if not e.get("failed") and e.get("numbered") and SL.STEP_FOLDER.match(folder) and "/" not in folder:
            heads.setdefault(folder, e["step"])
    out = []
    for e in lines:
        top = str(e.get("folder") or "").split("/", 1)[0]
        if not e.get("failed") and not e.get("numbered") and "was" not in e and not e.get("again") and \
                "in_folder_of" not in e and heads.get(top, e["step"]) != e["step"]:
            e = dict(e, step=heads[top], was=e["step"])
        out.append(e)
    return out


def merge_steps(lines):
    """One entry per step, in the order of the step numbers: the lines of one number (settle) are one step, with
    the title of the step, the files, Datasets and command lines of all its runs ('runs': the lines, when there
    is more than one; 'absorbed': the numbers that lines of an older log carried). Lines of runs that failed are
    passed over. An entry that is already merged comes back as it is."""
    groups = {}
    for e in settle(lines):
        if not e.get("failed"):
            groups.setdefault(e["step"], []).append(e)
    out = []
    for step in sorted(groups):
        g = groups[step]
        if len(g) == 1:
            out.append(g[0])
            continue
        head = next((e for e in g if e.get("numbered")), g[0])
        own = [e for e in g if "was" not in e] or [head]
        m = dict(head, title=own[-1].get("title") or head.get("title"))
        files = {}
        for e in g:
            for f in e.get("files", []):
                files[f["path"]] = f
        m["files"] = list(files.values())
        m["datasets"] = []
        for e in g:
            m["datasets"] += [d for d in e.get("datasets") or [] if d not in m["datasets"]]
        role = [e.get("role") for e in own if e.get("role") in SL.ROLES]
        if role:
            m["role"] = role[-1]
        if any(e.get("files_in_all") for e in g):
            m["files_in_all"] = sum(e.get("files_in_all") or len(e.get("files", [])) for e in g)
        m["runs"] = g
        m["absorbed"] = [e["was"] for e in g if "was" in e]
        out.append(m)
    return out


def _is_lite_script(name):
    return bool(name) and (Path(__file__).resolve().parent / os.path.basename(str(name))).is_file()


def own_scripts(e):
    """The scripts that a step ran and that are not scripts of cartoagent-lite: their paths as the command lines
    give them, each once."""
    import shlex
    found = []
    for run in e.get("runs") or [e]:
        try:
            words = shlex.split(run.get("command_line") or "")
        except ValueError:
            words = (run.get("command_line") or "").split()
        path = next((w for w in words[:4] if w.lower().endswith(".py")), None)
        if not path or "cartoagent_lite/" in path.replace("\\", "/") or _is_lite_script(path):
            continue
        if path not in found:
            found.append(path)
    return found


def _is_whole_figure(name):
    """figure.png or <x>.figure.png: the figure a step was made for. Other pictures beside it (where the fields
    lie, a preview) are working pictures of that step."""
    stem = name.rsplit(".", 1)[0].lower()
    return stem == "figure" or stem.endswith(".figure")


def _not_shown_twice(pictures):
    """Split the pictures of a step into those to show and those that are another form of a picture that is
    shown: (shown, {path: why it is only listed}).

    <x>.png beside <x>.figure.png is the bare picture of the same thing. <x>_preview.png (also -preview, .preview)
    beside <x>.png is a smaller copy. The pictures in a folder out/ or panels/ beside a figure.png (or
    <x>.figure.png) are the single panels of that figure."""
    made = {f["name"][:-len(".figure.png")] for f in pictures if f["name"].lower().endswith(".figure.png")}
    stems = {}
    for f in pictures:
        folder = f["path"].rsplit("/", 1)[0] if "/" in f["path"] else ""
        stems.setdefault(folder, set()).add(f["name"].rsplit(".", 1)[0].lower())
    whole = {folder for folder, names in stems.items() if any(n == "figure" or n.endswith(".figure") for n in names)}
    shown, listed = [], {}
    for f in pictures:
        folder = f["path"].rsplit("/", 1)[0] if "/" in f["path"] else ""
        stem = f["name"].rsplit(".", 1)[0]
        base = re.sub(r"[._-]preview$", "", stem, flags=re.I)
        parent, _, last = folder.rpartition("/")
        if stem in made:
            listed[f["path"]] = "the bare picture"
        elif base != stem and base.lower() in stems[folder]:
            listed[f["path"]] = "a preview"
        elif last.lower() in PARTS_FOLDERS and parent in whole:
            listed[f["path"]] = "a panel"
        else:
            shown.append(f)
    return shown, listed


def _other_forms(f, pictures, twice):
    """The pictures of a step that show the same figure as `f` in another form and can stand in for it on the
    page: its preview (<x>_preview.png beside <x>.png) and the picture without its frame (<x>.png beside
    <x>.figure.png). [(file, "a preview" or "the bare picture")]. A single panel is not the figure."""
    folder, stem = f["path"].rpartition("/")[0], f["name"].rsplit(".", 1)[0].lower()
    found = []
    for g in pictures:
        why = twice.get(g["path"])
        if why not in STAND_INS or g["path"].rpartition("/")[0] != folder:
            continue
        other = g["name"].rsplit(".", 1)[0].lower()
        if (why == "a preview" and re.sub(r"[._-]preview$", "", other) == stem) or \
                (why == "the bare picture" and stem == other + ".figure"):
            found.append((g, why))
    return found


_AGENT_LINES = (re.compile(r"[ \t]*Lines in angle brackets are to be filled in\.?"),)


def for_reader(text):
    """A text of a step as the page shows it: without HTML comments (a script writes a line that is meant for the
    agent as <!-- ... -->) and without the known sentences that tell the agent how to fill a file in."""
    text = re.sub(r"<!--.*?-->[ \t]*\n?", "", text, flags=re.S)
    for pattern in _AGENT_LINES:
        text = pattern.sub("", text)
    return text


def _step_datasets(root, e, there, pictures):
    """The Datasets of a step: those the log holds and those its command lines name, then, for a step with
    pictures, the catalog addresses that
    its own settings, caption and short text files name (a spec file, a caption that lists its panels). A step
    without pictures (a survey, a table of candidates) may name many Datasets that were only looked at."""
    found = list(e.get("datasets") or [])
    for run in e.get("runs") or [e]:
        found += [a for a in SL.addresses_in(run.get("command_line") or "") if a not in found]
    for f in there if pictures else []:
        if f["kind"] not in ("settings", "caption", "text") or f["size"] > SCAN_BYTES or \
                not f["name"].lower().endswith((".yaml", ".yml", ".json", ".md", ".txt")):
            continue
        try:
            text = (Path(root) / f["path"]).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        found += [a for a in SL.addresses_in(text) if a not in found]
    return found


def build_steps(root, entries, notes, where=None):
    """What the page shows for each step, read from the files as they are now, in the order of the step numbers.
    `entries` are lines of the log or steps already merged (merge_steps). `where` is the plan of the ZIP
    (plan_zip): each file then also carries 'zip' (its path inside the ZIP) or 'left' (why it is not in). A file
    that a later step wrote again is shown there; one that a later run wrote again and then failed is not shown
    (its name is given).

    Each step carries 'role': "result" (a figure the reader came for), "working" (material made on the way) or
    None. It is the mark of the log (--role); without one, what is known of the script (OLD_ROLES); else "result"
    when a figure of the step has a caption file; else "working" when the step has pictures and was made by a
    script that is not one of cartoagent-lite; else None."""
    root = Path(root)
    entries = merge_steps(entries)
    placed = where["names"] if where else {}
    left = {x["path"]: x["why"] for x in where["left"]} if where else {}
    elsewhere = {x["path"]: x["zip"] for x in where["left"] if x.get("zip")} if where else {}
    last_writer = {}
    for e in settle(SL.read_log(root, failed=None)):      # every line in order, those of failed runs too
        for f in e["files"]:
            last_writer[f["path"]] = "failed" if e.get("failed") else e["step"]
    for e in entries:                                     # entries not read from the log (a test, a caller)
        for f in e.get("files", []):
            last_writer.setdefault(f["path"], e["step"])
    steps = []
    for e in entries:
        files = [dict(f, name=f["path"].rsplit("/", 1)[-1]) for f in e.get("files", [])]
        again = sorted({last_writer[f["path"]] for f in files
                        if last_writer[f["path"]] not in (e["step"], "failed")})
        spoiled = [f["path"] for f in files if last_writer[f["path"]] == "failed"]
        mine = [f for f in files if last_writer[f["path"]] == e["step"]]
        for f in mine:
            f["there"] = (root / f["path"]).is_file()
            f["size"] = (root / f["path"]).stat().st_size if f["there"] else 0
            f["zip"], f["left"] = placed.get(f["path"]), left.get(f["path"])
            f["compact"] = bool(where and where.get("compact"))
            f["in_full"] = elsewhere.get(f["path"])       # its path in the full ZIP, for the page of the compact one
        there = [f for f in mine if f["there"]]
        pictures = [f for f in there if f["kind"] == "figure" and f["name"].lower().endswith(SHOWN_AS_PICTURE)]
        every = pictures
        pictures, twice = _not_shown_twice(pictures)
        for f in pictures:
            f["forms"] = _other_forms(f, every, twice)
        pictures.sort(key=lambda f: not _is_whole_figure(f["name"]))      # the figure of the step comes first
        captions = {(_caption_key(f["name"]), f["path"].rsplit("/", 1)[0]): f for f in there if f["kind"] == "caption"}
        groups, used = [], set()
        for f in pictures:
            stem, folder, best = _figure_stem(f["name"]), f["path"].rsplit("/", 1)[0], None
            for (key, cfolder), cap in captions.items():
                if cfolder == folder and (stem == key or stem.startswith(key + ".")):
                    if best is None or len(key) > len(_caption_key(best["name"])):
                        best = cap
            if best is not None and groups and groups[-1]["caption"] is best:
                groups[-1]["figures"].append(f)
            else:
                groups.append({"figures": [f], "caption": best})
            if best is not None:
                used.add(best["path"])
        shown = 0
        for g in groups:
            keep = g["figures"][:max(0, FIGURES_SHOWN - shown)]
            g["listed"], g["figures"] = g["figures"][len(keep):], keep
            shown += len(keep)
            g["text"] = _without_title(for_reader((root / g["caption"]["path"]).read_text(
                encoding="utf-8", errors="replace")), e.get("title")) if g["caption"] else ""
        tables = []
        for f in there:
            # a figure's legend table is part of the figure: listed under "all files", not shown as a table
            if f["kind"] == "table" and len(tables) < TABLES_SHOWN and not _is_legend(f["name"]):
                t = read_table(root / f["path"])
                if t:
                    tables.append((f, t))
        texts = []
        for f in there:
            if f["kind"] == "caption" and f["path"] not in used:          # a caption whose figure is not shown
                texts.append((f, "markdown", for_reader((root / f["path"]).read_text(encoding="utf-8",
                                                                                      errors="replace"))))
            elif f["kind"] == "text" and f["name"].lower().endswith(".md") and f["size"] <= MARKDOWN_BYTES:
                texts.append((f, "markdown", for_reader((root / f["path"]).read_text(encoding="utf-8",
                                                                                      errors="replace"))))
            elif f["kind"] == "text" and f["name"].lower().endswith(".txt"):
                with open(root / f["path"], encoding="utf-8", errors="replace") as fh:
                    lines = fh.read().splitlines()
                more = len(lines) - TEXT_LINES
                texts.append((f, "plain", "\n".join(lines[:TEXT_LINES]) +
                              (f"\n… {more} more lines in the file" if more > 0 else "")))
        role = e.get("role") if e.get("role") in SL.ROLES else OLD_ROLES.get((e.get("script"), e.get("command")))
        scripts = own_scripts(e)
        if role is None and any(g["caption"] for g in groups):
            role = "result"
        elif role is None and groups and scripts:
            role = "working"
        steps.append({"entry": e, "note": notes["steps"].get(e["step"], ""), "groups": groups, "tables": tables,
                      "texts": texts, "files": mine, "again": again, "spoiled": spoiled, "role": role,
                      "twice": twice, "datasets": _step_datasets(root, e, there, pictures), "scripts": scripts})
    return steps


# ----------------------------------------------------------------------------------------- pictures in the page

_KINDS = {"png": "png", "jpg": "jpeg", "jpeg": "jpeg", "gif": "gif"}


def picture(path, side=FIGURE_SIDE, max_bytes=FIGURE_BYTES, pixels_cap=None):
    """The picture as it goes into the page: {'uri': a data address or None, 'bytes', 'was': (w, h) or None,
    'now': (w, h) or None, 'reduced': bool, 'why': None, or why it is not shown}.

    A picture whose longer side is above `side` pixels is made smaller; one whose file is above `max_bytes` is
    written again (PNG, or JPEG on white when that is smaller). A picture that is small enough goes in as the
    file's own bytes. A picture above PIXELS_CAP pixels (`pixels_cap`, when given) is not shown ('uri' None): it
    is too large to make smaller here. Without Pillow, or for a file Pillow cannot read, a file up to `max_bytes` goes in as it is and a larger
    one is not shown."""
    data = Path(path).read_bytes()
    kind = _KINDS[str(path).rsplit(".", 1)[-1].lower()]
    cap = PIXELS_CAP if pixels_cap is None else pixels_cap
    out = {"uri": None, "bytes": 0, "was": None, "now": None, "reduced": False, "why": None}
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image is not None:
        saved = Image.MAX_IMAGE_PIXELS
        try:
            # Pillow's own guard stops at about 179 million pixels and warns above 89 million; the cap here
            # decides instead, before a picture is decoded
            Image.MAX_IMAGE_PIXELS = None
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with Image.open(io.BytesIO(data)) as im:
                    w, h = out["was"] = out["now"] = im.size
                    if w * h > cap:
                        out["why"] = (f"the picture is {w:,} × {h:,} pixels, above the {cap / 1e6:g} million "
                                      "pixels this page can make smaller")
                        return out
                    if max(w, h) > side or len(data) > max_bytes:
                        im.load()
                        # made smaller before its colours are widened, so a large picture is not held twice
                        small = im.convert("RGBA") if im.mode in ("P", "PA") else \
                            im.convert("L") if im.mode == "1" else im
                        if max(small.size) > side:
                            small.thumbnail((side, side))
                        small = small.convert("RGBA" if small.mode in ("RGBA", "LA", "PA") else "RGB")
                        buf = io.BytesIO()
                        small.save(buf, format="PNG", optimize=True)
                        best, best_kind = buf.getvalue(), "png"
                        if len(best) > max_bytes:
                            flat = Image.new("RGB", small.size, (255, 255, 255))
                            flat.paste(small, mask=small.split()[-1] if small.mode == "RGBA" else None)
                            buf = io.BytesIO()
                            flat.save(buf, format="JPEG", quality=85, optimize=True)
                            if len(buf.getvalue()) < len(best):
                                best, best_kind = buf.getvalue(), "jpeg"
                        if len(best) < len(data) or small.size != (w, h):
                            data, kind, out["now"], out["reduced"] = best, best_kind, small.size, True
        except Exception:                          # a picture Pillow cannot read: the rule below
            out["was"] = out["now"] = None
            if len(data) > max_bytes:
                out["why"] = (f"the file ({_size(len(data))}) could not be read to make it smaller, and it is above "
                              f"{max_bytes / 1e6:g} MB")
                return out
        finally:
            Image.MAX_IMAGE_PIXELS = saved
    elif len(data) > max_bytes:
        out["why"] = (f"the file is above {max_bytes / 1e6:g} MB, and without the Python package Pillow it cannot be "
                      "made smaller")
        return out
    out.update(uri=f"data:image/{kind};base64," + base64.b64encode(data).decode("ascii"), bytes=len(data))
    return out


def has_pillow():
    """Can pictures be made smaller here (the Python package Pillow)?"""
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        return False
    return True


def _uri_len(n, kind):
    """The length of the data address of a picture file of `n` bytes."""
    return len(f"data:image/{kind};base64,") + 4 * ((n + 2) // 3)


class _Decoded:
    """A picture read once, to be written at several sizes (picture() reads the file for each size). Raises when
    Pillow is missing, the file cannot be read, or the picture is above the cap of pixels."""

    def __init__(self, path, pixels_cap=None):
        from PIL import Image
        self.data = Path(path).read_bytes()
        cap = PIXELS_CAP if pixels_cap is None else pixels_cap
        saved = Image.MAX_IMAGE_PIXELS
        try:
            Image.MAX_IMAGE_PIXELS = None
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with Image.open(io.BytesIO(self.data)) as im:
                    if im.size[0] * im.size[1] > cap:
                        raise ValueError("above the cap of pixels")
                    im.load()
                    im = im.convert("RGBA") if im.mode in ("P", "PA") else im.convert("L") if im.mode == "1" else im
                    self.im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "PA") else "RGB")
        finally:
            Image.MAX_IMAGE_PIXELS = saved
        self.size = self.im.size
        self.png_over = None          # from this side on, a PNG is above FIGURE_BYTES and a JPEG is smaller

    def at(self, side):
        """The picture with its longer side at `side` pixels (its own size when that is smaller), as picture()
        gives it: PNG, or JPEG on white when the PNG is above FIGURE_BYTES and the JPEG is smaller."""
        from PIL import Image
        w, h = self.size
        small = self.im
        if side < max(w, h):
            small = self.im.resize((max(1, round(w * side / max(w, h))), max(1, round(h * side / max(w, h)))),
                                   Image.BICUBIC, reducing_gap=2.0)
        best, kind = None, "png"
        if self.png_over is None or side < self.png_over:
            buf = io.BytesIO()
            small.save(buf, format="PNG", optimize=True)
            best = buf.getvalue()
        if best is None or len(best) > FIGURE_BYTES:
            flat = Image.new("RGB", small.size, (255, 255, 255))
            flat.paste(small, mask=small.split()[-1] if small.mode == "RGBA" else None)
            buf = io.BytesIO()
            flat.save(buf, format="JPEG", quality=85, optimize=True)
            if best is None or len(buf.getvalue()) < len(best):
                if best is not None:
                    self.png_over = side
                best, kind = buf.getvalue(), "jpeg"
        return {"uri": f"data:image/{kind};base64," + base64.b64encode(best).decode("ascii"), "bytes": len(best),
                "was": self.size, "now": small.size, "reduced": True, "why": None}


def _larger(path, now, share, top=None, pixels_cap=None):
    """A larger form of a picture that the page shows reduced (`now`, as picture() gave it), whose data address is
    at most `share` characters long: the file itself when it fits, else the largest size found that fits, up to
    `top` pixels on the longer side (None: up to the picture's own size). A picture above `top` goes in as the
    file itself all the same when the file fits, is not larger than the picture made at `top` pixels, and holds no
    more pixels than a square of `top` pixels. None when nothing larger fits."""
    if not now.get("uri") or not now.get("was") or not now.get("now"):
        return None
    path = Path(path)
    w, h = now["was"]
    own, lo = max(w, h), max(now["now"])
    hi = min(top or own, own)
    kind = _KINDS[path.name.rsplit(".", 1)[-1].lower()]
    if hi >= own and _uri_len(path.stat().st_size, kind) <= share:
        data = path.read_bytes()
        return {"uri": f"data:image/{kind};base64," + base64.b64encode(data).decode("ascii"), "bytes": len(data),
                "was": (w, h), "now": (w, h), "reduced": False, "why": None}
    if hi <= lo:
        return None
    try:
        dec = _Decoded(path, pixels_cap)
    except Exception:                                  # cannot be read here: it stays as it is
        return None
    if now["uri"].startswith("data:image/jpeg"):
        dec.png_over = lo
    elif kind == "png" and len(dec.data) > FIGURE_BYTES:
        dec.png_over = own
    best = dec.at(hi)
    if hi < own and w * h <= hi * hi and len(dec.data) <= best["bytes"] and _uri_len(len(dec.data), kind) <= share:
        return {"uri": f"data:image/{kind};base64," + base64.b64encode(dec.data).decode("ascii"),
                "bytes": len(dec.data), "was": (w, h), "now": (w, h), "reduced": False, "why": None}
    if len(best["uri"]) <= share:
        return best
    best = None
    while hi - lo > max(8, lo // GROW_STEP):
        mid = (lo + hi) // 2
        made = dec.at(mid)
        if len(made["uri"]) <= share:
            lo, best = mid, made
        else:
            hi = mid
    return best


def pictures_for_page(root, figures, max_mb=MAX_MB, results=None, text_bytes=0, pixels_cap=None):
    """Each figure of the page as picture() makes it, keyed by path, and what was done to keep the page under
    `max_mb`: None when the usual sizes fit, else {'result_side', 'working_side' (the longest side shown of each
    kind; 0: working pictures are named, not shown), 'results', 'working' (how many there are), 'dropped': [paths
    of result figures taken off], 'no_pillow': True when Pillow is missing, so that no picture could be made
    smaller}.

    `results` are the paths of the result figures; every other figure is a working picture. When no figure is a
    result figure, all of them count as result figures. `text_bytes` is the size of the page without its
    pictures.

    A figure that cannot be shown (above PIXELS_CAP pixels, or a file that cannot be read) and has another form
    among its 'forms' ([(file, what it is)]: its preview, the picture without its frame) is shown as the largest
    of these that can be read. Its entry then carries 'stand': {'file', 'form', 'full': (w, h) of the full picture
    or None, 'why'}.

    The sizes. First the usual ones (FIGURE_SIDE, FIGURE_BYTES). When they do not fit, the sizes of SIZE_LEVELS
    are tried in turn: result figures stay largest, working pictures are made small first and then only named.
    Then the room that is left under the limit is used: each result figure that is shown reduced is made as
    large as its share of the room allows, up to its own size (the file itself when it fits) and up to MAIN_SIDE
    pixels on the longer side; what is still left
    goes to the working pictures, up to FIGURE_SIDE pixels and never above a result figure that is reduced. If
    no level fits, result figures are taken off the page from the last one backwards, so the page always ends
    under the limit; each is named where it would stand, and the room that is then left goes to the figures that
    stay, in the same way."""
    root = Path(root)
    paths = [f["path"] for f in figures]
    forms = {f["path"]: f.get("forms") or [] for f in figures}
    results = {p for p in paths if results is None or p in results} or set(paths)
    budget = max_mb * 1024 * 1024 - text_bytes - PAGE_MARGIN
    cache, source, stand = {}, {}, {}

    def make(path, side, max_bytes):
        key = (path, side, max_bytes)
        if key not in cache:
            cache[key] = picture(root / source.get(path, path), side, max_bytes, pixels_cap)
        return dict(cache[key], stand=stand[path]) if path in stand else cache[key]

    for p in paths:                                       # a figure that cannot be shown: another form of it
        full = make(p, FIGURE_SIDE, FIGURE_BYTES)
        if full["uri"] is not None or not full["why"]:
            continue
        best = None
        for g, form in forms[p]:
            if not (root / g["path"]).is_file():
                continue
            other = picture(root / g["path"], FIGURE_SIDE, FIGURE_BYTES, pixels_cap)
            area = other["was"][0] * other["was"][1] if other["was"] else 0
            if other["uri"] and (best is None or area > best[0]):
                best = (area, g, form)
        if best:
            source[p] = best[1]["path"]
            stand[p] = {"file": best[1], "form": best[2], "full": full["was"], "why": full["why"]}
            del cache[(p, FIGURE_SIDE, FIGURE_BYTES)]

    def fill(made):
        """Use the room that is left: result figures first, then working pictures."""
        def grow(group, top):
            todo = [p for p in group if made[p]["uri"] and made[p]["reduced"]]
            for i, p in enumerate(todo):
                have = len(made[p]["uri"])
                share = have + (budget - _uri_bytes(made)) // (len(todo) - i)
                if share < have * 1.1:                    # too little room to show a difference
                    continue
                new = _larger(root / source.get(p, p), made[p], share, top, pixels_cap)
                if new:
                    made[p] = dict(new, stand=stand[p]) if p in stand else new
        grow([p for p in paths if p in results], MAIN_SIDE)
        reduced = [max(made[p]["now"]) for p in paths if p in results and made[p]["uri"] and made[p]["reduced"]
                   and made[p]["now"]]
        grow([p for p in paths if p not in results], min([FIGURE_SIDE] + reduced))

    def longest(made, group, otherwise):
        sides = [max(made[p]["now"]) for p in group if made[p]["uri"] and made[p]["now"]]
        return max(sides) if sides else otherwise

    off = {"uri": None, "bytes": 0, "was": None, "now": None, "reduced": False, "why": LEFT_OUT}
    pillow = has_pillow()
    made = {p: make(p, FIGURE_SIDE, FIGURE_BYTES) for p in paths}
    if _uri_bytes(made) <= budget:
        if pillow:
            fill(made)
        return made, None
    info = {"results": len(results), "working": len(paths) - len(results), "dropped": [], "no_pillow": not pillow}
    # without Pillow no picture can be made smaller: working pictures are only named, then result figures go
    for result_side, working_side in SIZE_LEVELS if pillow else ((FIGURE_SIDE, 0),):
        made = {}
        for p in paths:
            if p in results:
                made[p] = make(p, result_side, FIGURE_BYTES if result_side >= FIGURE_SIDE else 600_000)
            elif working_side:
                made[p] = make(p, working_side, working_side * 120)
            else:
                made[p] = dict(off)
        info.update(result_side=result_side, working_side=working_side)
        if _uri_bytes(made) <= budget:
            if pillow:
                fill(made)
                info.update(result_side=longest(made, [p for p in paths if p in results], result_side),
                            working_side=longest(made, [p for p in paths if p not in results], working_side)
                            if working_side else 0)
            return made, info
    for p in reversed(paths):
        if made[p]["uri"]:
            made[p] = dict(off)
            info["dropped"].insert(0, p)
            if _uri_bytes(made) <= budget:
                break
    if pillow and _uri_bytes(made) <= budget:
        fill(made)
        info.update(result_side=longest(made, [p for p in paths if p in results], info["result_side"]),
                    working_side=longest(made, [p for p in paths if p not in results], info["working_side"])
                    if info["working_side"] else 0)
    return made, info


def _uri_bytes(made):
    return sum(len(p["uri"]) for p in made.values() if p["uri"])


# ------------------------------------------------------------------------------------------ the ZIP and its names


def session_name(root, entries, name=None):
    """The name in front of -summary.html and -results.zip: --name, or the folder's name (with the folder above
    it when the folder has an everyday name such as 'results') and the date and minute of the first step
    (kidney-20261203-1405). Two sessions get the same name only when their folders have the same name and their
    first steps began in the same minute."""
    if name:
        return SL.safe_name(name)
    root = Path(root).resolve()
    base = root.name or "results"
    if base.lower() in EVERYDAY_NAMES and root.parent.name and root.parent.name.lower() not in EVERYDAY_NAMES:
        base = f"{root.parent.name}-{base}"
    day = re.match(r"^(\d{4})-(\d\d)-(\d\d)(?:T(\d\d):(\d\d))?", str(entries[0].get("time", ""))) \
        if entries else None
    if not day:
        return SL.safe_name(base)
    y, mo, d, hh, mm = day.groups()
    return SL.safe_name(f"{base}-{y}{mo}{d}" + (f"-{hh}{mm}" if hh else ""))


def _step_of_folder(rel):
    m = SL.STEP_FOLDER.match(rel.split("/", 1)[0]) if "/" in rel else None
    return int(m.group(1)) if m else None


def plan_zip(root, lines, include_large=False, large_mb=LARGE_MB, own=()):
    """Which files of the results folder go into the ZIP, and under which path.

    Every file below the results folder is taken, in the order of a plain listing (so the numbered step folders
    come in order), except: at the top, the log, the notes and the files that report.py wrote itself (they go in
    anew); a link to a file or a folder; and, unless include_large, a file above `large_mb` MB and a file inside
    a working folder (WORK_FOLDERS). A file at the top whose name is one of `own` (the names report.py puts at the
    top of the ZIP) gets the results folder's name in front. `lines` are the lines of the log in order, those of
    runs that failed included (SL.read_log(root, failed=None)): a file that a run without --step wrote and then
    failed, and that no later step wrote again, is marked in MANIFEST.tsv.

    A file keeps its folder. Its name stays too, unless a file of its step folder has the same name as a file
    elsewhere in the session (capital letters ignored): then every file of that step folder gets the folder's
    name in front (02-overlay/map.png -> 02-overlay/02-overlay.map.png; a figure, its caption and its tables
    keep names that belong together). The files of a run that failed (failed-<NN>-<NAME>/) always get their
    folder's name in front and never change the names of the steps. A name that is still shared (folders inside a step) gets its whole folder
    path in front. Returns {'files': [{'path', 'zip', 'size', 'step', 'kind'}], 'names': {path: zip},
    'left': [{'path', 'size', 'why'}], 'renamed': n, 'same': [names that are still shared]}."""
    root = Path(root).resolve()
    writer = {}
    for e in settle(lines):
        for f in e.get("files", []):
            writer[f["path"]] = None if e.get("failed") else e["step"]
    by_failed = {p for p, step in writer.items() if step is None}
    limit = large_mb * 1024 * 1024
    own = {n.lower() for n in own}
    files, left = [], []
    for base, dirs, names in os.walk(root):
        for d in sorted(dirs):
            if (Path(base) / d).is_symlink():             # os.walk does not go into a link: name it
                rel = (Path(base) / d).relative_to(root).as_posix()
                left.append({"path": rel + "/", "size": 0, "why": "a link to a folder, not a folder"})
        dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not (Path(base) / d).is_symlink())
        top = Path(base) == root
        for n in sorted(names):
            p = Path(base) / n
            rel = p.relative_to(root).as_posix()
            if n == ".DS_Store" or (top and (n in (SL.LOG_NAME, SL.NOTES_NAME) or
                                             n.startswith(SL.RUNNING_PREFIX) or
                                             ((SL.is_page(n) or n.endswith(COMPACT_END)) and
                                              SL.written_by_report(p)))):
                continue                                  # written anew at the top of the ZIP
            try:
                size = p.lstat().st_size if p.is_symlink() else p.stat().st_size
            except OSError:
                continue
            why = None
            if p.is_symlink():
                why = "a link, not a file"
            elif not include_large and any(part.lower() in WORK_FOLDERS for part in rel.split("/")[:-1]):
                why = "in a working folder"
            elif not include_large and size > limit:
                why = f"larger than {large_mb:g} MB"
            if why:
                left.append({"path": rel, "size": size, "why": why})
            else:
                files.append({"path": rel, "zip": rel if not (top and n.lower() in own) else
                              f"{SL.safe_name(root.name)}.{n}", "size": size, "kind": SL.kind_of(n),
                              "step": writer.get(rel) or (None if rel in by_failed else _step_of_folder(rel)),
                              "failed": rel in by_failed or rel.startswith(SL.FAILED_PREFIX)})
    def base(path):
        return path.rsplit("/", 1)[-1].lower()

    def apart(path):                                      # the folder of a run that failed
        return "/" in path and path.startswith(SL.FAILED_PREFIX)

    count = {}
    for f in files:
        if not apart(f["path"]):
            count[base(f["path"])] = count.get(base(f["path"]), 0) + 1
    # every file of a top folder that holds a shared name gets the folder's name in front, so that a figure, its
    # caption and its tables keep names that belong together
    # (the files of a run that failed always get it, and do not change the names of the steps)
    marked = {f["path"].split("/", 1)[0] for f in files
              if "/" in f["path"] and (apart(f["path"]) or count[base(f["path"])] > 1)}
    renamed = sum(1 for f in files if f["zip"] != f["path"])
    for f in files:
        folder, _, name = f["path"].rpartition("/")
        if folder and folder.split("/", 1)[0] in marked:
            f["zip"] = f"{folder}/{folder.split('/', 1)[0]}.{name}"
            renamed += 1
    again = {}
    for f in files:
        again[base(f["zip"])] = again.get(base(f["zip"]), 0) + 1
    for f in files:                                       # still shared (folders inside a step): the whole path
        folder, _, name = f["path"].rpartition("/")
        if folder and again[base(f["zip"])] > 1:
            renamed += f["zip"] == f["path"]
            f["zip"] = f"{folder}/{'.'.join(folder.split('/'))}.{name}"
    seen = {}
    for f in files:
        seen.setdefault(f["zip"].rsplit("/", 1)[-1].lower(), []).append(f["zip"])
    for name in {SL.LOG_NAME.lower(), SL.NOTES_NAME.lower(), MANIFEST_NAME.lower(), "index.md"} | own:
        seen.setdefault(name, []).append(name)
    same = sorted(k for k, v in seen.items() if len(v) > 1)
    return {"files": files, "names": {f["path"]: f["zip"] for f in files}, "left": left, "renamed": renamed,
            "same": same, "shared": sum(1 for v in count.values() if v > 1)}


def plan_compact(plan, full_zip, compact_mb=COMPACT_MB, full_top=None):
    """The plan of the compact ZIP, from the plan of the full one (plan_zip): the same files under the same paths,
    without the single panels of a figure (the pictures in out/ or panels/ beside figure.png) and without every
    file above `compact_mb` MB, except a preview picture, which always stays. So a full-size figure that is large
    is left out and its preview is in, and tables, captions, settings and spec files are in unless one is above
    the size. 'left' holds what the full ZIP leaves out and, after it, what only the compact ZIP leaves out, each
    with its size and why (and that it is in `full_zip`). A preview is named as it is named inside the ZIP.
    'compact' says so for the page and for MANIFEST.tsv: {'full_zip', 'full_top' (the top folder of the full ZIP,
    by default its name without .zip), 'mb', 'only': the number of files that only the compact ZIP leaves out,
    'bytes': their size}."""
    limit = compact_mb * 1024 * 1024
    by_folder = {}
    for f in plan["files"]:
        if f["path"].lower().endswith(SHOWN_AS_PICTURE):
            by_folder.setdefault(f["path"].split("/", 1)[0] if "/" in f["path"] else "", []).append(
                {"path": f["path"], "name": f["path"].rsplit("/", 1)[-1]})
    form, previews = {}, {}
    for pictures in by_folder.values():                   # the pictures of one step folder, as the page sees them
        twice = _not_shown_twice(pictures)[1]
        form.update(twice)
        for g in pictures:
            if twice.get(g["path"]) == "a preview":
                folder, stem = g["path"].rpartition("/")[0], g["name"].rsplit(".", 1)[0]
                previews[(folder, re.sub(r"[._-]preview$", "", stem, flags=re.I).lower())] = \
                    plan["names"][g["path"]].rsplit("/", 1)[-1]
    files, only = [], []
    for f in plan["files"]:
        folder, _, name = f["path"].rpartition("/")
        why = None
        if form.get(f["path"]) == "a panel":
            why = "a single panel of a figure"
        elif f["size"] > limit and form.get(f["path"]) != "a preview":
            preview = previews.get((folder, name.rsplit(".", 1)[0].lower()))
            why = f"the full-size figure; its preview {preview} is inside" if preview else \
                f"larger than {compact_mb:g} MB"
        if why:
            only.append({"path": f["path"], "size": f["size"], "why": f"{why}; it is in {full_zip}",
                         "zip": f["zip"]})
        else:
            files.append(f)
    left = [dict(x, why=f"{x['why']}; in the results folder only") for x in plan["left"]] + only
    return {"files": files, "names": {f["path"]: f["zip"] for f in files}, "left": left,
            "renamed": plan["renamed"], "same": plan["same"], "shared": plan.get("shared", 0),
            "compact": {"full_zip": full_zip, "full_top": full_top or re.sub(r"\.zip$", "", full_zip, flags=re.I),
                        "mb": compact_mb, "only": len(only),
                        "bytes": sum(x["size"] for x in only)}}


def manifest_text(top, plan, own):
    """MANIFEST.tsv: one row per file of the ZIP with its size, then the files that were left out. In the compact
    ZIP, the row of a file that only it leaves out ends with the file's path inside the full ZIP, which is not
    always its path in the results folder (plan_zip puts a folder's name in front of some names)."""
    rows = ["path_in_zip\tbytes\tstep\tkind\tin_zip\tpath_in_results_folder\tnote"]
    for name, size in own:
        rows.append(f"{top}/{name}\t{size}\t\t{SL.kind_of(name)}\tyes\t\twritten by report.py")
    for f in plan["files"]:
        note = "" if f["zip"] == f["path"] else "name changed: the files of a run that failed" \
            if f["path"].startswith(SL.FAILED_PREFIX) else "name changed: report.py puts a file of this name at " \
            "the top of the ZIP" if "/" not in f["path"] else "name changed: a file name of this folder is used " \
            "elsewhere too"
        if f.get("failed") and not f["path"].startswith(SL.FAILED_PREFIX):
            note = "written by a run that failed: not a result" + (f"; {note}" if note else "")
        rows.append(f"{top}/{f['zip']}\t{f['size']}\t{f['step'] or ''}\t{f['kind']}\tyes\t{f['path']}\t{note}")
    full_top = (plan.get("compact") or {}).get("full_top")
    for x in plan["left"]:
        there = f", at {full_top}/{x['zip']}" if full_top and x.get("zip") else ""
        rows.append(f"\t{x['size']}\t{_step_of_folder(x['path']) or ''}\t{SL.kind_of(x['path'])}\tno\t{x['path']}\t"
                    f"left out: {x['why']}{there}")
    return "\n".join(rows) + "\n"


_STORED = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".gz", ".zip", ".parquet", ".pmtiles", ".bgz", ".xz", ".bz2")


def write_zip(path, root, top, plan, own):
    """Write the ZIP: the folder `top` with `own` ([(name, bytes)]: the page, index.md, the notes, the log), the
    MANIFEST.tsv and every file of the plan. Returns the number of files in it."""
    root, path = Path(root), Path(path)
    stamp = time.localtime(max((root / SL.LOG_NAME).stat().st_mtime, 315619200))[:6]
    sizes = [(name, len(data)) for name, data in own]
    tmp = path.with_name("." + path.name + ".tmp")
    try:
        # a file dated before 1980 (or after 2107) gets the nearest date a ZIP can hold, instead of a stop
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            z.comment = MARK.encode("ascii")
            for name, data in own + [(MANIFEST_NAME, manifest_text(top, plan, sizes).encode("utf-8"))]:
                info = zipfile.ZipInfo(f"{top}/{name}", stamp)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, data)
            for f in plan["files"]:
                kind = zipfile.ZIP_STORED if f["path"].lower().endswith(_STORED) else zipfile.ZIP_DEFLATED
                z.write(root / f["path"], f"{top}/{f['zip']}", compress_type=kind)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return len(own) + 1 + len(plan["files"])


def _remove_earlier(root, keep):
    """Remove a summary page or a ZIP that an earlier run of this script wrote under another session name, and a
    compact ZIP that this run does not write again (it would hold an older page)."""
    for p in Path(root).iterdir():
        if p in keep or not p.is_file():
            continue
        try:
            if p.name.endswith(SL.SUMMARY_END):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    ours = f'content="{MARK}"' in fh.read(1000)
            elif p.name.endswith((SL.ZIP_END, COMPACT_END)):
                with zipfile.ZipFile(p) as z:
                    ours = z.comment == MARK.encode("ascii")
            else:
                continue
            if ours:
                p.unlink()
        except (OSError, zipfile.BadZipFile):
            continue


# ---------------------------------------------------------------------------------------------------- the page

CSS = """
:root { color-scheme: light dark; --fg: #1c1e21; --bg: #ffffff; --soft: #5d6570; --line: #d9dde3; --panel: #f5f6f8;
  --link: #0b5cad; }
@media (prefers-color-scheme: dark) {
  :root { --fg: #e6e8eb; --bg: #15171a; --soft: #a3abb5; --line: #353a41; --panel: #1f2226; --link: #7db7f5; }
}
* { box-sizing: border-box; }
body { margin: 0 auto; padding: 1.5rem 1.2rem 4rem; max-width: 60rem; color: var(--fg); background: var(--bg);
  font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
h1 { font-size: 1.7rem; line-height: 1.25; margin: 0 0 .6rem; }
h2 { font-size: 1.3rem; line-height: 1.3; margin: 0 0 .3rem; }
h3 { font-size: 1.05rem; margin: 1.2rem 0 .3rem; }
h4, h5, h6 { font-size: 1rem; margin: 1rem 0 .3rem; }
a { color: var(--link); }
p { margin: .5rem 0; }
code, pre { font: .86em/1.45 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
code { background: var(--panel); padding: .08em .3em; border-radius: 3px; overflow-wrap: anywhere; }
pre { background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: .7rem .8rem;
  overflow-x: auto; white-space: pre; }
pre.wrap { white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { background: none; padding: 0; }
.meta { color: var(--soft); font-size: .88rem; margin: .1rem 0 .7rem; }
.top ul, nav ol { margin: .3rem 0; padding-left: 1.4rem; }
nav { border: 1px solid var(--line); border-radius: 8px; padding: .7rem 1rem; margin: 1.2rem 0; background: var(--panel); }
nav strong { display: block; margin-bottom: .2rem; }
nav ol { list-style: none; padding-left: 0; }
nav li { margin: .15rem 0; }
section.rules { margin: 1.2rem 0; }
section.step { border-top: 2px solid var(--line); margin-top: 2.2rem; padding-top: 1.1rem; }
.note { border-left: 4px solid var(--link); padding: .1rem .9rem; margin: .7rem 0 1rem; background: var(--panel);
  border-radius: 0 6px 6px 0; }
figure { margin: 1.2rem 0 1.6rem; }
figure img { display: block; max-width: 100%; height: auto; background: #ffffff; border: 1px solid var(--line);
  border-radius: 4px; margin-bottom: .5rem; }
figure img.wide { max-width: calc(100vw - 2.4rem); position: relative; left: 50%; transform: translateX(-50%); }
.label { font-weight: 600; margin: .2rem 0; }
.label code { font-weight: 400; }
.path { display: block; color: var(--soft); font-weight: 400; font-size: .8rem; }
nav.main { border-color: var(--link); }
nav details { margin: 0; }
nav summary { color: var(--fg); }
details.working { border: 1px dashed var(--line); border-radius: 6px; padding: .4rem .8rem; }
.warn { border-left-color: #b45309; }
.out { color: var(--soft); font-weight: 400; font-size: .88rem; }
figcaption { font-size: .93rem; }
.scroll { overflow-x: auto; margin: .4rem 0 1rem; }
table { border-collapse: collapse; font-size: .84rem; }
th, td { border: 1px solid var(--line); padding: .25rem .5rem; text-align: left; vertical-align: top; }
th { background: var(--panel); }
table.data th, table.data td { white-space: nowrap; }
details { margin: .6rem 0; }
summary { cursor: pointer; color: var(--soft); }
ul.files { font-size: .9rem; padding-left: 1.2rem; }
ul.files span { color: var(--soft); }
blockquote { margin: .5rem 0; padding-left: .9rem; border-left: 3px solid var(--line); color: var(--soft); }
""".strip()


def _esc(text):
    return html.escape(str(text), quote=False)


def _step_title(e):
    return f"{e['step']}. {e.get('title') or e.get('script', 'step')}"


def _meta(e, top=None):
    what = e.get("script", "")
    if e.get("command"):
        what += f" {e['command']}"
    folder = "" if e.get("folder") in (".", "", None) else e["folder"] + "/"
    where = (f"{top}/{folder}" if top else folder) or "the results folder"
    when = str(e.get("time", "")).replace("T", " ")[:16]
    return what, where, when


def _path(f, top=None, zipped=False):
    """The path of a file as a text shows it: inside the ZIP (with its top folder when `top` is given), or in the
    results folder for a text that lies there. A file that only the compact ZIP leaves out is shown by its path
    below the top folder of the full ZIP."""
    if not zipped or not f.get("zip"):
        return f.get("in_full") or f["path"] if zipped else f["path"]
    return f"{top}/{f['zip']}" if top else f["zip"]


def _outside(f, zipped):
    """Why a file named on the page is not in the ZIP, or None (also None for the page alone, --no-zip)."""
    if zipped and f.get("there", True) and not f.get("zip"):
        return f.get("left") or "left out"
    return None


def _out_words(f, why):
    """Where a file is that the ZIP of this page does not hold."""
    return f"not in this compact ZIP: {why}" if f.get("compact") else \
        f"in the results folder only, not in the ZIP: {why}"


def _path_html(f, top=None, zipped=False):
    """<code>path</code>, with a mark when the file is in the results folder only and not in the ZIP."""
    why = _outside(f, zipped)
    out = f"<code>{_esc(_path(f, top, zipped))}</code>"
    return out + (f' <span class="out">({_esc(_out_words(f, why))})</span>' if why else "")


def _path_md(f, zipped=False):
    why = _outside(f, zipped)
    return f"`{_path(f, None, zipped)}`" + (f" ({_out_words(f, why)})" if why else "")


def _files_line(f, top=None, zipped=False):
    state = _size(f["size"]) if f["there"] else "no longer there"
    if zipped and f["there"] and not f.get("zip"):
        state += f"; not in {'this compact' if f.get('compact') else 'the'} ZIP: {f.get('left') or 'left out'}"
    return _path(f, top, zipped), f"{f['kind']}, {state}"


def _homes():
    found = []
    for h in (str(Path.home()), os.path.realpath(str(Path.home()))):
        if len(h) > 1 and h not in found:
            found.append(h.rstrip("/"))
    return sorted(found, key=len, reverse=True)


_SCRIPT_PATH = re.compile(r"(?<![\w.~-])/[^\s'\"<>]*/(cartoagent_lite/)")


def hide_home(text):
    """The text with the user's home folder written as ~ and a script's full path as cartoagent_lite/<name>.py,
    so that the files handed over do not carry the user's folder names. Pictures inside a page (data addresses)
    are left as they are."""
    parts = re.split(r"(data:image/[a-z]+;base64,[A-Za-z0-9+/=]+)", text)
    for i in range(0, len(parts), 2):
        t = _SCRIPT_PATH.sub(r"\1", parts[i])
        for h in _homes():
            t = re.sub(re.escape(h) + r"(?=[/\s'\"<>`)\]]|$)", "~", t)
        parts[i] = t
    return "".join(parts)


def page_title(root, notes, title):
    return title or notes["title"] or f"Results in order: {Path(root).resolve().name}"


def datasets_of(steps):
    """The Datasets of a session, each once, in the order of the steps (steps of build_steps, or entries)."""
    found = []
    for e in steps:
        for d in e.get("datasets") or []:
            if d not in found:
                found.append(d)
    return found


def datasets_split(steps):
    """(the Datasets of the result steps, the Datasets named only in the other steps), from steps of build_steps.
    When no result step names a Dataset, every Dataset is in the first list and the second is empty."""
    first = datasets_of([s for s in steps if s.get("role") == "result"])
    if not first:
        return datasets_of(steps), []
    return first, [d for d in datasets_of(steps) if d not in first]


FAILED_WORDS = ("These runs stopped with an error after they had written files. They are not steps and have no "
                "number, and nothing they wrote is a result. A run with --step left its files in a folder of its "
                "own, failed-<NN>-<NAME>/; a run without --step left them among the other files, and they are "
                "named here.")
DATASETS_OPEN = 3                    # a longer list of Datasets is folded
CONTENTS_OPEN = 25                   # a longer list of steps is folded when the page has a list of main figures


def _n(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _main_steps(steps):
    """The steps that hold a result figure, when the page also has other steps (else the contents say it)."""
    main = [s for s in steps if s["role"] == "result" and s["groups"]]
    return main if len(main) < len(steps) else []


def _size_note(made, info, max_mb, full):
    """The one note at the top of the page on pictures shown smaller or left off, or None."""
    smaller = sum(1 for p in made.values() if p["reduced"])
    if info is None:
        if not smaller:
            return None
        return (f"{smaller} of {_n(len(made), 'figure')} {'is' if smaller == 1 else 'are'} shown smaller than "
                f"{'its file' if smaller == 1 else 'their files'}: a picture with a side above {FIGURE_SIDE} "
                f"pixels, or a file above {FIGURE_BYTES / 1e6:g} MB, is reduced for this page, a main figure only "
                f"as far as the page's limit of {max_mb:g} MB asks. {full}")
    r, w = info["results"], info["working"]
    if info.get("no_pillow"):
        words = [f"At their usual size the figures would make this page larger than {max_mb:g} MB, and without the "
                 "Python package Pillow no picture can be made smaller here."]
        if w:
            words.append(f"The {_n(w, 'working picture')} {'is' if w == 1 else 'are'} not shown: each step names "
                         "its pictures in its list of files.")
        if info["dropped"]:
            d = len(info["dropped"])
            words.append(f"Even so the page was too large, so the last {_n(d, 'figure')} {'is' if d == 1 else 'are'} "
                         "not shown; each is named where it would stand.")
        words.append("To see them, made smaller, install Pillow (python3 -m pip install pillow) and run report.py "
                     "again.")
        return " ".join(words + [full])
    words = [f"At their usual size the figures would make this page larger than {max_mb:g} MB, so pictures are "
             "shown smaller than their files."]
    if w:
        words.append(f"The {_n(r, 'main figure')} {'is' if r == 1 else 'are'} shown at up to "
                     f"{info['result_side']} pixels on the longer side.")
        what = (f"The {_n(w, 'working picture')} (of working steps, and beside a figure, such as where its fields "
                f"lie) {'is' if w == 1 else 'are'}")
        if info["working_side"]:
            words.append(f"{what} shown at up to {info['working_side']} pixels.")
        else:
            words.append(f"{what} not shown: each step names its pictures in its list of files.")
    else:
        words.append(f"The {_n(r, 'figure')} {'is' if r == 1 else 'are'} shown at up to {info['result_side']} "
                     "pixels on the longer side.")
    if info["dropped"]:
        d = len(info["dropped"])
        words.append(f"Even so the page was too large, so the last {_n(d, 'figure')} {'is' if d == 1 else 'are'} "
                     "not shown; each is named where it would stand.")
    return " ".join(words + [full])


def _missing_scripts(steps, kept_scripts):
    """{script path: [step numbers]} for the steps made by a script of the session's own that is not among the
    files handed over. `kept_scripts`: the file names that are (lower case), or None for no check."""
    found = {}
    if kept_scripts is None:
        return found
    for s in steps:
        s["missing"] = [x for x in s["scripts"] if x.replace("\\", "/").rsplit("/", 1)[-1].lower() not in kept_scripts]
        for x in s["missing"]:
            found.setdefault(x, []).append(s["entry"]["step"])
    return found


def _step_list(numbers):
    """Step numbers as words: '4 to 7, 9 and 12'."""
    runs = []
    for n in sorted(numbers):
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    bits = [str(a) if a == b else f"{a} and {b}" if b == a + 1 else f"{a} to {b}" for a, b in runs]
    return bits[0] if len(bits) == 1 else ", ".join(bits[:-1]) + " and " + bits[-1]


def _figure_words(e, f, pictures):
    """The words after a figure's number: the title of its step for the figure of the step (the only picture of
    the step, or its one figure.png or <x>.figure.png beside other pictures, such as where the fields lie); for
    the other pictures of a step that shows several, the name of the file, which tells them apart. `pictures`:
    the pictures of the step."""
    whole = [p for p in pictures if _is_whole_figure(p["name"])]
    own = len(pictures) == 1 or (len(whole) == 1 and whole[0]["path"] == f["path"])
    return e["title"] if own and e.get("title") else f["name"]


def _stand_words(pm, top, zipped, f):
    """The one line under a figure that is shown as another form of itself (its preview, the picture without its
    frame), as HTML: what is shown, how large the full picture is and where it is."""
    st = pm["stand"]
    what = "its preview" if st["form"] == "a preview" else "the picture without its frame"
    shown = f", {pm['was'][0]:,} × {pm['was'][1]:,} pixels" if pm.get("was") else ""
    if pm.get("was") and pm.get("now") and tuple(pm["now"]) != tuple(pm["was"]):
        shown += f", made smaller for this page: {pm['now'][0]:,} × {pm['now'][1]:,} pixels"
    size = f"{st['full'][0]:,} × {st['full'][1]:,} pixels" if st.get("full") else _size(f.get("size") or 0)
    place = "is in the ZIP at the path above" if zipped and f.get("zip") else \
        "is the file at the path above" if not zipped else "is where the path above says"
    return (f"Shown here: {what} ({_path_html(st['file'], top, zipped)}{shown}). The full picture, {size}, is too "
            f"large to put into this page; it {place}.")


def _twice_words(twice):
    kinds = {}
    for why in twice.values():
        kinds[why] = kinds.get(why, 0) + 1
    names = {"a panel": ("single panel", "single panels"), "a preview": ("preview", "previews"),
             "the bare picture": ("picture without its frame", "pictures without their frames")}
    return ", ".join(_n(n, *names[why]) for why, n in kinds.items())


def render_html(root, entries, notes, title=None, max_mb=MAX_MB, where=None, top=None, zip_name=None, failed=(),
                kept_scripts=None, report=None, compact=None):
    """The page. With `where` (the plan of the ZIP), `top` (the ZIP's top folder) and `zip_name`, every path on
    the page is the file's path inside the ZIP; without them, its path from the results folder. `kept_scripts`:
    the names of the files handed over (lower case), to say which step was made by a script that is not among
    them; None for no check. `report`, when a dict is given, gets 'figures', 'not_shown', 'size' (what
    pictures_for_page did, or None), 'stand_ins' (figures shown as another form of themselves), 'shown' ({path:
    (w, h) as shown}), 'scripts_missing' ({path: [steps]}), 'main' (the result steps) and 'working' (the working
    steps). `compact`, when given, is {'where': the plan of the compact ZIP (plan_compact), 'top', 'zip_name',
    'write'}: the room for the pictures is what the longer of the two pages leaves, so that both hold the same
    pictures, and the page is the same whether the compact ZIP is written or not. With 'write', the page of the
    compact ZIP is made too, with the paths of that ZIP, and put into `report` as 'compact_page'."""
    kinds = [(where, top, zip_name)] + ([(compact["where"], compact["top"], compact["zip_name"])] if compact else [])
    blank = {"uri": "", "bytes": 0, "was": None, "now": None, "reduced": False, "why": None}
    sets = []
    for w, t, z in kinds:
        steps = build_steps(root, entries, notes, w)
        missing = _missing_scripts(steps, kept_scripts)
        figures = [f for s in steps for g in s["groups"] for f in g["figures"]]
        results = set()
        for s in steps:                                   # the main figures: in a result step, the figures with
            if s["role"] == "result":                     # a caption (all of them when none has one); where the
                captioned = [g for g in s["groups"] if g["caption"]] or s["groups"]   # step has a figure.png, only it
                found = {f["path"] for g in captioned for f in g["figures"]}
                whole = {f["path"] for g in s["groups"] for f in g["figures"] if _is_whole_figure(f["name"])}
                results |= whole or found
            elif s["role"] is None:                       # a step without a mark is shown open: its figures too
                results |= {f["path"] for g in s["groups"] for f in g["figures"]}
        args = (root, steps, notes, title, max_mb, w, t, z, failed, missing, results)
        sets.append((args, steps, missing, figures, results,
                     len(_page(*args, {f["path"]: blank for f in figures}, None).encode("utf-8"))))
    args, steps, missing, figures, results, _ = sets[0]
    made, info = pictures_for_page(root, figures, max_mb, results, max(x[-1] for x in sets))
    page = _page(*args, made, info)
    if report is not None:
        report.update(figures=sum(1 for p in made.values() if p["uri"]),
                      not_shown=sum(1 for p in made.values() if not p["uri"]), size=info, scripts_missing=missing,
                      stand_ins=sum(1 for p in made.values() if p["uri"] and p.get("stand")),
                      stand_forms=sorted({p["stand"]["form"] for p in made.values() if p["uri"] and p.get("stand")}),
                      shown={k: p["now"] for k, p in made.items() if p["uri"] and p["now"]},
                      main=[s["entry"]["step"] for s in _main_steps(steps)],
                      working=[s["entry"]["step"] for s in steps if s["role"] == "working"],
                      gone=sum(1 for s in steps for f in s["files"] if not f.get("there")))
        if compact and compact.get("write", True):
            report["compact_page"] = _page(*sets[1][0], made, info)
    return page


def _page(root, steps, notes, title, max_mb, where, top, zip_name, failed, missing, results, made, info):
    root = Path(root)
    zipped = where is not None
    placed = where["names"] if zipped else {}
    compact = where.get("compact") if zipped else None
    hidden = sum(1 for p in made.values() if not p["uri"] and p["why"] and p["why"] != LEFT_OUT)
    name = page_title(root, notes, title)
    o = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         f'<meta name="generator" content="{MARK}">',
         f"<title>{_esc(name)}</title>", f"<style>\n{CSS}\n</style>", "</head>", "<body>",
         '<header class="top">', f"<h1>{_esc(name)}</h1>"]
    count = f'{_n(len(steps), "step")}, in the order of their numbers. '
    if compact:
        o.append(f'<p class="meta">{count}This page is one file: every figure shown is inside it, and it opens '
                 f"without a network. It is the page of the compact ZIP <code>{_esc(zip_name)}</code>, which holds "
                 "the smaller files (as a rule every table, caption and settings file) and the previews of the "
                 "figures; a path on this page is the file's place "
                 "inside that ZIP. A file marked as not in this compact ZIP is in the full ZIP "
                 f"<code>{_esc(compact['full_zip'])}</code>, at the path shown, below its top folder.</p>")
    elif zipped:
        o.append(f'<p class="meta">{count}This page is one file: every figure shown is inside it, and it opens '
                 f"without a network. All the files are in <code>{_esc(zip_name)}</code>; a path on this page is "
                 "the file's place inside that ZIP.</p>")
    else:
        o.append(f'<p class="meta">{count}File paths start at the folder that holds this page.</p>')
    full = (f"The full pictures are at the paths shown: in this compact ZIP, or, where a path is marked, in "
            f"{compact['full_zip']}.") if compact else "The full pictures are in the ZIP at the paths shown." \
        if zipped else "The full pictures are the files at the paths shown."
    note = _size_note(made, info, max_mb, full)
    if note:
        o.append(f'<p class="note">{_esc(note)}</p>')
    no_pillow = sum(1 for p in made.values() if not p["uri"] and p["why"] and "Pillow" in p["why"])
    if hidden and no_pillow == hidden:
        o.append(f'<p class="note">{hidden} figure{"s are" if hidden != 1 else " is"} not shown on this page, '
                 f"because without the Python package Pillow a file above {FIGURE_BYTES / 1e6:g} MB cannot be made "
                 "smaller here (python3 -m pip install pillow, then run report.py again). Each is named under its "
                 "number, with where the file is.</p>")
    elif hidden:
        o.append(f'<p class="note">{hidden} figure{"s are" if hidden != 1 else " is"} not shown on this page, '
                 f"because {'they are' if hidden != 1 else 'it is'} too large to make smaller here (above "
                 f"{PIXELS_CAP / 1e6:g} million pixels, or a file above {FIGURE_BYTES / 1e6:g} MB that could not be "
                 "read" + (", or made smaller without the Python package Pillow" if no_pillow else "") +
                 "). Each is named under its number, with where the file is.</p>")
    if compact:
        both = len(where["left"]) - compact["only"]
        o.append(f'<p class="note">{_n(compact["only"], "file")} ({_size(compact["bytes"])}) '
                 f"{'is' if compact['only'] == 1 else 'are'} not in this compact ZIP: the single panels of a figure, "
                 f"and files above {compact['mb']:g} MB (a full-size figure whose preview is inside, among them). "
                 f"{'It is' if compact['only'] == 1 else 'They are'} in the full ZIP "
                 f"<code>{_esc(compact['full_zip'])}</code>."
                 + (f" {_n(both, 'more file')} {'is' if both == 1 else 'are'} in neither ZIP (large files and "
                    "working folders)." if both else "") +
                 " Each is named in the list of files of its step and in <code>MANIFEST.tsv</code> inside this "
                 "ZIP, with its size.</p>")
    elif zipped and where["left"]:
        o.append(f'<p class="note">{len(where["left"])} file{"s are" if len(where["left"]) != 1 else " is"} not '
                 f"in the ZIP (large files and working folders). {'They are' if len(where['left']) != 1 else 'It is'} "
                 "named in the list of files of its step and in <code>MANIFEST.tsv</code> inside the ZIP.</p>")
    handed = "in the ZIP" if zipped else "in the results folder (outside its working folders)"
    for path, numbers in missing.items():
        o.append(f'<p class="note warn">Step{"s" if len(numbers) != 1 else ""} {_step_list(numbers)} '
                 f'{"were" if len(numbers) != 1 else "was"} made by a script that is not {handed}: '
                 f"<code>{_esc(path)}</code>. Without that script {'they' if len(numbers) != 1 else 'it'} cannot "
                 "be made again from the files handed over.</p>")
    o.append("</header>")
    if notes["summary"]:
        o.append('<section class="summary"><h2>Summary</h2>' + markdown_html(notes["summary"]) + "</section>")
    if notes.get("rules"):
        o.append(f'<section class="rules"><h2>{RULES_HEAD}</h2>' + markdown_html(notes["rules"]) + "</section>")
    elif notes.get("rules_tables"):
        o.append(f'<section class="rules"><h2>{RULES_HEAD}</h2>')
        lead, one = _rules_lead(notes["rules_tables"])
        if not one:
            o.append(f'<p class="meta">{_esc(lead)} {_esc(RULES_TABLE_NOTE)}</p>')
        for t in notes["rules_tables"]:
            n, path = _rules_from(t, placed if zipped else None, top)
            o.append(f'<p class="meta">{_esc(lead)} (<code>{_esc(path)}</code>). {_esc(RULES_TABLE_NOTE)}</p>' if one
                     else f'<p class="meta">Step {n} (<code>{_esc(path)}</code>)</p>')
            o.append('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{_esc(c)}</th>" for c in t["header"]) +
                     "</tr></thead><tbody>" +
                     "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in r) + "</tr>" for r in t["rows"]) +
                     "</tbody></table></div>")
            if t["more"]:
                o.append(f'<p class="meta">{_n(t["more"], "more row")} in the file.</p>')
        o.append("</section>")
    main = _main_steps(steps)
    if main:
        o.append('<nav class="main"><strong>Main figures</strong><ol>')
        for s in main:
            e = s["entry"]
            o.append(f'<li><a href="#step-{e["step"]}">{_esc(_step_title(e))}</a></li>')
        o.append("</ol></nav>")
    ds, other_ds = datasets_split(steps)

    def listed(xs):
        return "<ul>" + "".join(f"<li><code>{_esc(d)}</code></li>" for d in xs) + "</ul>"
    if ds and other_ds:
        more = (f"<details><summary>{_n(len(other_ds), 'more Dataset')} named only in other steps (candidates, "
                f"overviews, screens)</summary>{listed(other_ds)}</details>")
        if len(ds) > DATASETS_OPEN:
            o.append(f'<details class="datasets"><summary>Datasets of the main figures ({len(ds)})</summary>'
                     f"{listed(ds)}{more}</details>")
        else:
            o.append(f'<p class="meta">Dataset{"s" if len(ds) > 1 else ""} of the main figures</p>{listed(ds)}'
                     f'<div class="datasets">{more}</div>')
    elif ds:
        if len(ds) > DATASETS_OPEN:
            o.append(f'<details class="datasets"><summary>Datasets ({len(ds)})</summary>{listed(ds)}</details>')
        else:
            o.append(f"<p class=\"meta\">Dataset{'s' if len(ds) > 1 else ''}</p>{listed(ds)}")
    folded = bool(main) and len(steps) > CONTENTS_OPEN
    o.append(f'<nav><details{"" if folded else " open"}><summary><strong>Contents</strong>'
             f'{f" (all {len(steps)} steps)" if folded else ""}</summary><ol>')
    for s in steps:
        e = s["entry"]
        mark = ' <span class="out">working material</span>' if s["role"] == "working" else ""
        o.append(f'<li><a href="#step-{e["step"]}">{_esc(_step_title(e))}</a>{mark}</li>')
    for k, (heading, _) in enumerate(notes["more"], 1):
        o.append(f'<li><a href="#more-{k}">{_esc(heading)}</a></li>')
    if failed:
        o.append('<li><a href="#failed">Runs that failed</a></li>')
    o.append("</ol></details></nav>")
    for s in steps:
        e = s["entry"]
        runs = e.get("runs") or [e]
        what, place, when = _meta(e, top if zipped else None)
        o.append(f'<section class="step" id="step-{e["step"]}">')
        o.append(f"<h2>{_esc(_step_title(e))}</h2>")
        o.append(f'<p class="meta"><code>{_esc(what)}</code> · {_esc(when)} · '
                 f'{f"{len(runs)} runs · " if len(runs) > 1 else ""}files in <code>{_esc(place)}</code></p>')
        if s["note"]:
            o.append('<div class="note">' + markdown_html(s["note"], top=4) + "</div>")
        if s["again"]:
            o.append('<p class="meta">Files of this step were written again in step '
                     f"{', '.join(str(n) for n in s['again'])}; they are shown there.</p>")
        if s["spoiled"]:
            one = len(s["spoiled"]) == 1
            o.append(f'<p class="meta">{len(s["spoiled"])} file{"" if one else "s"} of this step '
                     f"{'was' if one else 'were'} written again by a run that failed, so "
                     f"{'it is' if one else 'they are'} not shown and {'is not a result' if one else 'are not results'}"
                     ": " +
                     ", ".join(f"<code>{_esc(x)}</code>" for x in s["spoiled"][:20]) + ".</p>")
        body, k, pictures = [], 0, 0
        shown_here = [f for g in s["groups"] for f in g["figures"]]
        off = 0
        for g in s["groups"]:
            part = len(body)
            body.append("<figure>")
            for f in g["figures"]:
                k += 1
                pm = made[f["path"]]
                if pm["why"] == LEFT_OUT and f["path"] not in results:      # a working picture: counted below
                    off += 1
                    continue
                body.append(f'<p class="label">Figure {e["step"]}.{k}. {_esc(_figure_words(e, f, shown_here))}'
                            f'<span class="path">{_path_html(f, top, zipped)}</span></p>')
                if pm["uri"] is None:
                    where_now = "The file is in the ZIP at the path above." if zipped and f.get("zip") else \
                        "The file is in the results folder at the path above." if not zipped else \
                        "The file is not in this compact ZIP: the path above says where it is." if compact else \
                        "The file is in neither this page nor the ZIP."
                    body.append(f'<p class="meta">Not shown: {_esc(pm["why"])}. {where_now}</p>')
                    continue
                pictures += 1
                # a main figure wider than the text may use the width of the window
                wide = ' class="wide"' if f["path"] in results and (pm["now"] or (0, 0))[0] > WIDE_PX else ""
                body.append(f'<img alt="Figure {e["step"]}.{k}: {html.escape(f["name"])}" src="{pm["uri"]}"{wide}>')
                if pm.get("stand"):
                    body.append(f'<p class="meta">{_stand_words(pm, top, zipped, f)}</p>')
            if g["listed"]:
                more = len(g["listed"])
                body.append(f'<p class="meta">{_n(more, "more picture")} of this step '
                            f"{'is' if more == 1 else 'are'} not shown; {'it is' if more == 1 else 'they are'} in "
                            "the list of files below.</p>")
            if g["text"]:
                body.append("<figcaption>" + caption_html(g["text"]) + "</figcaption>")
            body.append("</figure>")
            if len(body) == part + 2:                    # nothing of this figure is shown
                del body[part:]
        if off:
            body.append(f'<p class="meta">{_n(off, "picture")} of this step {"is" if off == 1 else "are"} not '
                        f"shown, to keep this page under {max_mb:g} MB; {'it is' if off == 1 else 'they are'} "
                        "in the list of files below.</p>")
        stood = {made[f["path"]]["stand"]["file"]["path"] for f in shown_here
                 if made[f["path"]]["uri"] and made[f["path"]].get("stand")}
        twice = {k: v for k, v in s["twice"].items() if k not in stood}
        if twice:
            body.append(f'<p class="meta">Other forms of the figure above are in the list of files below and are '
                        f"not shown: {_esc(_twice_words(twice))}.</p>")
        for f, kind, text in s["texts"]:
            shown = _path_html(f, top, zipped)
            if kind == "plain":
                body.append(f'<p class="label">Printed by the script {shown}</p>')
                body.append(f"<pre>{_esc(text)}</pre>")
            else:
                body.append(f'<details><summary>{_esc(f["name"])} ({shown})</summary>'
                            + markdown_html(text, top=4) + "</details>")
        for f, (header, rows, n_rows, n_cols) in s["tables"]:
            more = f", {min(n_cols, TABLE_COLS)} of {n_cols} columns" if n_cols > TABLE_COLS else ""
            body.append(f'<p class="label">Table {_path_html(f, top, zipped)}</p>')
            body.append(f'<p class="meta">the first {min(n_rows, TABLE_ROWS)} of {n_rows} rows{more}</p>')
            body.append(table_html(header, rows, markdown=False))
        if s["role"] == "working" and body:
            holds = [_n(pictures, "picture")] if pictures else []
            holds += [_n(len(s["texts"]), "text")] if s["texts"] else []
            holds += [_n(len(s["tables"]), "table")] if s["tables"] else []
            o.append('<details class="working"><summary>Working material of this step'
                     f'{": " + ", ".join(holds) if holds else ""}</summary>')
            o += body
            o.append("</details>")
        else:
            o += body
        if s["files"]:
            o.append(f'<details><summary>All {len(s["files"])} files of this step</summary><ul class="files">')
            for f in s["files"]:
                path, words = _files_line(f, top, zipped)
                o.append(f"<li><code>{_esc(path)}</code> <span>{_esc(words)}</span></li>")
            if e.get("files_in_all"):
                o.append(f"<li><span>and {e['files_in_all'] - len(e['files'])} more files in the folder</span></li>")
            o.append("</ul></details>")
        if len(runs) > 1:
            o.append(f"<details><summary>Commands ({len(runs)} runs)</summary>" +
                     "".join('<pre class="wrap">' + _esc(r.get("command_line") or "") + "</pre>" for r in runs) +
                     "</details>")
        else:
            o.append('<details><summary>Command</summary><pre class="wrap">' + _esc(e.get("command_line") or "") +
                     "</pre></details>")
        o.append("</section>")
    for k, (heading, body) in enumerate(notes["more"], 1):
        o.append(f'<section class="step" id="more-{k}"><h2>{_esc(heading)}</h2>' + markdown_html(body) +
                 "</section>")
    if failed:
        o.append(f'<section class="step" id="failed"><h2>Runs that failed</h2><p class="meta">{_esc(FAILED_WORDS)}'
                 "</p><ul>")
        for e in failed:
            what, place, when = _meta(e, top if zipped else None)
            o.append(f"<li>{_esc(e.get('title') or what)} <span class=\"meta\">(<code>{_esc(what)}</code> · "
                     f"{_esc(when)} · files in <code>{_esc(place)}</code>)</span>")
            if not e.get("numbered"):                    # its files lie among others: name them
                names = [placed.get(f["path"], f["path"]) for f in e["files"]]
                o.append(f'<br><span class="meta">It wrote {len(e["files"])} file'
                         f'{"s" if len(e["files"]) != 1 else ""} there, which are not results: ' +
                         ", ".join(f"<code>{_esc(f'{top}/{n}' if zipped else n)}</code>" for n in names[:20]) +
                         (" and more" if len(names) > 20 else "") + ".</span>")
            o.append("</li>")
        o.append("</ul></section>")
    o += ["</body>", "</html>", ""]
    return hide_home("\n".join(o))


class _Tags(html.parser.HTMLParser):
    """The tags of a page, with their attributes, and the text of its <style> blocks. Text shown on the page
    (escaped) is not a tag, so a table cell that reads href="x" is not taken for a link."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.styles, self._in_style = [], [], False

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        self._in_style = tag == "style"

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_style:
            self.styles.append(data)


def page_problems(page):
    """What would make the page depend on anything outside itself: a list of short sentences, empty when the page
    is one file that opens anywhere. Links may lead to a place on the page (#...) or to an https:// address."""
    parser = _Tags()
    parser.feed(page)
    parser.close()
    found = []
    for tag, attrs in parser.tags:
        if tag in ("script", "link", "iframe", "object", "embed", "base", "frame", "audio", "video", "source"):
            found.append(f"the page holds {tag}")
        src = attrs.get("src")
        if tag == "img" and not (src or "").startswith("data:image/"):
            found.append(f"a picture is not inside the page: {(src or '')[:80]}")
        elif tag != "img" and src is not None:
            found.append(f"a {tag} loads {src[:80]}")
        href = attrs.get("href")
        if href is not None and not href.startswith(("#", "https://")):
            found.append(f"a link leads to a file or an address that is not https: {href[:80]}")
        if "url(" in (attrs.get("style") or "") or (attrs.get("srcset") or attrs.get("background")):
            found.append(f"a {tag} loads a file through its style")
    style = "".join(parser.styles)
    if "url(" in style or "@import" in style:
        found.append("the page's style loads a file")
    return found


def _lower_headings(text, by=2):
    """The same Markdown with its headings `by` levels lower, so that a caption's title stays below its step."""
    out, fenced = [], False
    for line in text.split("\n"):
        if re.match(r"^\s*(```|~~~)", line):
            fenced = not fenced
        m = None if fenced else re.match(r"^(#{1,6})(\s+.*)$", line)
        out.append("#" * min(6, len(m.group(1)) + by) + m.group(2) if m else line)
    return "\n".join(out)


def _md_cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def _md_text(text):
    """A title as plain words in Markdown: one line, with the signs that Markdown reads as layout shown as they
    are (a title such as 'counts_per_region [draft] *new*' stays what was written)."""
    text = " ".join(str(text).split())
    return re.sub(r"([\\`*_\[\]<>|#~])", r"\\\1", text)


def render_markdown(root, entries, notes, title=None, where=None, page_name="index.html", failed=()):
    """index.md. With `where` (the plan of the ZIP) the paths are those inside the ZIP, from the folder that
    holds index.md there; without it, the paths in the results folder."""
    steps = build_steps(root, entries, notes, where)
    zipped = where is not None
    o = [f"# {_md_text(page_title(root, notes, title))}", ""]
    o += [f"{len(steps)} step{'s' if len(steps) != 1 else ''}, in the order of their numbers. File paths start at "
          f"the folder that holds this page. The same content with the figures inside one file: `{page_name}`.", ""]
    if notes["summary"]:
        o += ["## Summary", "", notes["summary"], ""]
    if notes.get("rules"):
        o += [f"## {RULES_HEAD}", "", _lower_headings(notes["rules"]), ""]
    elif notes.get("rules_tables"):
        o += [f"## {RULES_HEAD}", ""]
        lead, one = _rules_lead(notes["rules_tables"])
        if not one:
            o += [f"{lead} {RULES_TABLE_NOTE}", ""]
        for t in notes["rules_tables"]:
            n, path = _rules_from(t, where["names"] if zipped else None)
            o += [f"{lead} (`{path}`). {RULES_TABLE_NOTE}" if one else f"Step {n} (`{path}`)", "",
                  "| " + " | ".join(_md_cell(c) for c in t["header"]) + " |",
                  "| " + " | ".join("---" for _ in t["header"]) + " |"] + \
                 ["| " + " | ".join(_md_cell(c) for c in r) + " |" for r in t["rows"]] + [""]
            if t["more"]:
                o += [f"{_n(t['more'], 'more row')} in the file.", ""]
    main = _main_steps(steps)
    if main:
        o += ["## Main figures", ""] + [f"- {_md_text(_step_title(s['entry']))}" for s in main] + [""]
    ds, other_ds = datasets_split(steps)
    if ds:
        o += [f"## Dataset{'s' if len(ds) > 1 else ''}", ""] + \
             (["Of the main figures:", ""] if other_ds else []) + [f"- `{d}`" for d in ds] + [""]
        if other_ds:
            o += ["Named only in other steps (candidates, overviews, screens):", ""] + \
                 [f"- `{d}`" for d in other_ds] + [""]
    o += ["## Contents", ""] + [f"- {_md_text(_step_title(s['entry']))}" +
                                (" (working material)" if s["role"] == "working" else "") for s in steps] + \
         [f"- {_md_text(h)}" for h, _ in notes["more"]] + [""]
    for s in steps:
        e = s["entry"]
        what, place, when = _meta(e)
        o += [f"## {_md_text(_step_title(e))}", "", f"`{what}` · {when} · files in `{place}`", ""]
        if s["note"]:
            o += [_lower_headings(s["note"]), ""]
        if s["again"]:
            o += [f"Files of this step were written again in step {', '.join(str(n) for n in s['again'])}; they are "
                  "shown there.", ""]
        if s["spoiled"]:
            one = len(s["spoiled"]) == 1
            o += [f"{len(s['spoiled'])} file{'' if one else 's'} of this step {'was' if one else 'were'} written "
                  f"again by a run that failed, so {'it is' if one else 'they are'} not shown and "
                  f"{'is not a result' if one else 'are not results'}: " +
                  ", ".join(f"`{x}`" for x in s["spoiled"][:20]) + ".", ""]
        k, shown_here = 0, [f for g in s["groups"] for f in g["figures"]]
        for g in s["groups"]:
            for f in g["figures"]:
                k += 1
                shown = _path(f, None, zipped)
                label = f"**Figure {e['step']}.{k}. {_md_text(_figure_words(e, f, shown_here))}**"
                if _outside(f, zipped):                  # not beside index.md in the ZIP: named, not linked
                    o += [f"{label} {_path_md(f, zipped)}", ""]
                    continue
                o += [f"{label} `{shown}`", "", f"![Figure {e['step']}.{k}](<{shown}>)", ""]
            if g["listed"]:
                o += [f"{_n(len(g['listed']), 'more picture')} of this step: see the files of this step.", ""]
            if g["text"]:
                o += [_lower_headings(g["text"]), ""]
        if s["twice"]:
            o += [f"Other forms of the figure above are among the files of this step and are not shown: "
                  f"{_twice_words(s['twice'])}.", ""]
        for f, kind, text in s["texts"]:
            if kind == "plain":
                o += [f"Printed by the script ({_path_md(f, zipped)}):", "", "```", text, "```", ""]
            else:
                o += [f"Text of {_path_md(f, zipped)}:", "", _lower_headings(text.strip()), ""]
        for f, (header, rows, n_rows, n_cols) in s["tables"]:
            more = f", {min(n_cols, TABLE_COLS)} of {n_cols} columns" if n_cols > TABLE_COLS else ""
            o += [f"**Table** {_path_md(f, zipped)} (the first {min(n_rows, TABLE_ROWS)} of {n_rows} rows{more})",
                  "", "| " + " | ".join(_md_cell(c) for c in header) + " |", "|" + " --- |" * len(header)]
            o += ["| " + " | ".join(_md_cell(c) for c in r + [""] * (len(header) - len(r))) + " |" for r in rows]
            o.append("")
        if s["files"]:
            o += ["Files of this step:", ""]
            o += ["- `{}` ({})".format(*_files_line(f, None, zipped)) for f in s["files"]]
            o.append("")
        runs = e.get("runs") or [e]
        o += ["Command:" if len(runs) == 1 else f"Commands ({len(runs)} runs):", "", "```"] + \
             [r.get("command_line") or "" for r in runs] + ["```", ""]
    for heading, body in notes["more"]:
        o += [f"## {_md_text(heading)}", "", body, ""]
    if failed:
        o += ["## Runs that failed", "", FAILED_WORDS, ""]
        names = where["names"] if zipped else {}
        for e in failed:
            what, place, when = _meta(e)
            o.append(f"- {_md_text(e.get('title') or what)} (`{what}` · {when} · files in `{place}`)")
            if not e.get("numbered"):
                o[-1] += (f"; it wrote {len(e['files'])} file{'s' if len(e['files']) != 1 else ''} there, which are "
                          "not results: " + ", ".join(f"`{names.get(f['path'], f['path'])}`"
                                                      for f in e["files"][:20]) +
                          (" and more" if len(e["files"]) > 20 else ""))
        o.append("")
    o += [f"<!-- {MARK} -->", ""]
    return hide_home("\n".join(o).rstrip("\n") + "\n")


def notes_for_steps(notes, entries):
    """Put a '## Step N' note whose step is not in the log at the end of the page, under a heading that says so
    (it is never dropped). Returns (the step numbers of such notes, the steps that have no note)."""
    known = [e["step"] for e in entries]
    for e in entries:                                     # a note for a number that became part of this step
        for n in e.get("absorbed") or []:
            if n in notes["steps"] and n not in known:
                notes["steps"][e["step"]] = (notes["steps"].get(e["step"], "") + "\n\n" +
                                             notes["steps"].pop(n)).strip()
    lost = sorted(n for n in notes["steps"] if n not in known)
    for n in reversed(lost):
        notes["more"].insert(0, (f"Note for step {n} (the log has no step {n})", notes["steps"].pop(n)))
    return lost, [n for n in known if not notes["steps"].get(n)]


MANIFEST_HEAD = "path_in_zip\tbytes\tstep\tkind\tin_zip\tpath_in_results_folder"


def names_back(root):
    """An unpacked results ZIP of report.py: inside the ZIP some files have their folder's name in front, while the
    log names them as they were in the results folder. Each such file is given back its name in the results
    folder, from MANIFEST.tsv at the top (it lists both), when the log lists that name and no file has it yet.
    Returns the number of files renamed (0 for a results folder that is not an unpacked ZIP)."""
    root = Path(root)
    path = root / MANIFEST_NAME
    if not path.is_file() or path.is_symlink():
        return 0
    try:
        text = path.read_text(encoding="utf-8")
        if not text.startswith(MANIFEST_HEAD):
            return 0
        rows = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
    except (OSError, UnicodeError, csv.Error):
        return 0
    logged = {f["path"] for e in SL.read_log(root, failed=None) for f in e.get("files", [])}
    n = 0
    for r in rows:
        inside, want = str(r.get("path_in_zip") or ""), str(r.get("path_in_results_folder") or "")
        if r.get("in_zip") != "yes" or "/" not in inside or want not in logged:
            continue
        inside = inside.split("/", 1)[1]                  # the ZIP's top folder is the unpacked folder
        if inside == want or any(".." in Path(p).parts or Path(p).is_absolute() for p in (inside, want)):
            continue
        a, b = root / inside, root / want
        if a.is_file() and not a.is_symlink() and not b.exists() and b.parent.is_dir():
            try:
                a.rename(b)
            except OSError:
                continue
            n += 1
    return n


def build(root, title=None, notes_file=None, max_mb=MAX_MB, name=None, with_zip=True, include_large=False,
          large_mb=LARGE_MB, report=None, compact=False, compact_mb=COMPACT_MB):
    """Write the summary page, index.html (the same page), index.md and the ZIP into the results folder.

    Returns [summary page, ZIP, then index.html and index.md] (without the ZIP when with_zip is False; without
    index.html or index.md when the results folder holds a file of that name that report.py did not write: it is
    left as it is). `report`, when a dict is given, is filled with what a caller may print: 'name', 'figures',
    'not_shown', 'files_in_zip', 'left', 'renamed', 'same', 'lost_notes', 'no_notes', 'steps', 'failed',
    'problems', 'kept' (the names left as they were), 'names_back' (files of an unpacked ZIP given back the
    names the log has: names_back), 'rules' ("notes" when the notes have a section "Rules applied", "table" when
    a step's rules_applied.tsv is shown in its place, else None), 'rules_head' (the heading of that section as the
    notes write it, also when nothing is under it; None without one), 'rules_tables' ([(step, path)] of such tables)
    and 'rules_scripts' (the scripts the session ran after which that section is expected).

    With `compact`, <name>-compact.zip is written beside the full ZIP (plan_compact: without the single panels and
    without files above `compact_mb` MB, a preview always in), with a page of its own whose paths are those of
    the compact ZIP. `report` then gets 'compact': {'path', 'files', 'bytes', 'left': the number of files only it
    leaves out, 'left_bytes'}. It is not among the paths returned."""
    root = Path(root)
    entries = merge_steps(SL.read_log(root))
    if not entries:
        raise ReportError(f"There is no {SL.LOG_NAME} with a step in {root}: give the results folder that holds it "
                          "(a lite script writes it there when it is run).")
    back = names_back(root)                               # an unpacked results ZIP: the names the log gives
    failed = SL.read_failed(root)
    notes = read_notes(notes_file or root / SL.NOTES_NAME)
    lost, bare = notes_for_steps(notes, entries)
    notes["rules_tables"] = [] if notes["rules"] else rules_tables(root, entries)
    session = session_name(root, entries, name)
    top = session + "-results"
    page, archive = root / (session + SL.SUMMARY_END), root / (session + SL.ZIP_END)
    small = root / (session + COMPACT_END)
    if compact and not with_zip:
        raise ReportError("The compact ZIP is written beside the full ZIP and says which files are only in the "
                          "full one: give --compact without --no-zip.")
    for p in ((page, archive) if with_zip else (page,)) + ((small,) if compact else ()):
        if p.exists() and not SL.written_by_report(p):
            raise ReportError(f"The results folder already holds {p.name}, which report.py did not write: give "
                              "another session name with --name.")
    plan = plan_zip(root, SL.read_log(root, failed=None), include_large, large_mb,
                    own=(page.name, "index.md", MANIFEST_NAME))
    kept_scripts = {f["path"].rsplit("/", 1)[-1].lower() for f in plan["files"]}
    plan = plan if with_zip else None
    info = report if report is not None else {}
    # the compact ZIP is planned also when it is not written: its page has the longer text, and the pictures are
    # sized for it, so that the page is the same with and without --compact
    lean = plan_compact(plan, archive.name, compact_mb, top) if with_zip else None
    lean_top = session + COMPACT_END[:-len(".zip")]
    text = render_html(root, entries, notes, title, max_mb, plan, top, archive.name, failed, kept_scripts, info,
                       {"where": lean, "top": lean_top, "zip_name": small.name, "write": compact} if lean else None)
    _remove_earlier(root, ((page, archive) if with_zip else (page,)) + ((small,) if compact else ()))
    page.write_text(text, encoding="utf-8")
    paths, kept = [page], []
    for extra, body in (("index.html", lambda: text),
                        ("index.md", lambda: render_markdown(root, entries, notes, title, None, page.name, failed))):
        p = root / extra
        if p.exists() and not SL.written_by_report(p):         # a file of the user's or of a script: kept
            kept.append(extra)
            continue
        p.write_text(body(), encoding="utf-8")
        paths.append(p)
    info.update(name=session, lost_notes=lost, no_notes=bare, steps=len(entries), failed=len(failed),
                problems=page_problems(text), files_in_zip=0, left=[], renamed=0, same=[], kept=kept,
                page_bytes=len(text.encode("utf-8")), max_mb=max_mb, names_back=back,
                rules="notes" if notes["rules"] else "table" if notes["rules_tables"] else None,
                rules_head=notes["rules_head"],
                rules_tables=[(t["step"], t["path"]) for t in notes["rules_tables"]],
                rules_scripts=rules_scripts(entries))
    if with_zip:
        log_text = (root / SL.LOG_NAME).read_text(encoding="utf-8", errors="replace")
        own = [(page.name, text.encode("utf-8")),
               ("index.md", render_markdown(root, entries, notes, title, plan, page.name, failed).encode("utf-8")),
               (SL.LOG_NAME, hide_home(log_text).encode("utf-8"))]
        notes_path = Path(notes_file) if notes_file else root / SL.NOTES_NAME
        if notes_path.is_file():
            own.append((SL.NOTES_NAME, hide_home(notes_path.read_text(encoding="utf-8", errors="replace"))
                        .encode("utf-8")))
        info.update(files_in_zip=write_zip(archive, root, top, plan, own), left=plan["left"],
                    renamed=plan["renamed"], same=plan["same"])
        paths.insert(1, archive)
        if compact:
            own = [(page.name, info.pop("compact_page").encode("utf-8")),
                   ("index.md", render_markdown(root, entries, notes, title, lean, page.name, failed)
                    .encode("utf-8"))] + own[2:]
            n = write_zip(small, root, lean_top, lean, own)
            info["compact"] = {"path": small, "files": n, "bytes": small.stat().st_size,
                               "left": lean["compact"]["only"], "left_bytes": lean["compact"]["bytes"]}
    return paths


def _parser():
    p = argparse.ArgumentParser(
        description="The two files to hand over at the end of a session: <name>-summary.html (one page to view, "
                    "every figure inside it) and <name>-results.zip (all the results, with a list of the files). "
                    "index.html (the same page) and index.md are written too. Nothing is uploaded.")
    p.add_argument("root", nargs="?", default=SL.DEFAULT_ROOT, metavar="RESULTS",
                   help=f"the results folder that holds {SL.LOG_NAME} (default {SL.DEFAULT_ROOT})")
    p.add_argument("--title", metavar="TEXT", help="the title of the page (default: the first '# ' line of the "
                                                   "notes file, else the folder's name)")
    p.add_argument("--notes", metavar="FILE", help=f"the notes file with the summary and a '## Step N' part per "
                                                   f"step (default <RESULTS>/{SL.NOTES_NAME})")
    p.add_argument("--name", metavar="NAME", help="the session name in front of -summary.html and -results.zip "
                                                  "(default: the folder's name and the date and minute of the "
                                                  "first step)")
    p.add_argument("--max-mb", type=float, default=MAX_MB, metavar="N",
                   help=f"the page is kept under this size (default {MAX_MB:g}): above it, working pictures (of "
                        "working steps, and beside a figure) are made small first and then only named, while the "
                        "main figures stay the largest; as the last resort the figures at the end are named, not "
                        "shown")
    p.add_argument("--no-zip", action="store_true", help="write the page only, with paths from the results folder")
    p.add_argument("--large-mb", type=float, default=LARGE_MB, metavar="N",
                   help=f"a file above this size is left out of the ZIP and named in its list (default "
                        f"{LARGE_MB:g})")
    p.add_argument("--compact", action="store_true",
                   help="also write <name>" + COMPACT_END + ", a small ZIP to share or to host: the page, the notes, "
                        "the list of files, every preview picture and every other file up to --compact-mb (tables, "
                        "captions, settings and spec files are as a rule that small); without the single panels of "
                        "a figure and without any larger file, a table too (a full-size figure whose preview is "
                        "in, among them). Its list of files names what was left out, with the size and the path in "
                        "the full ZIP, which holds all of it")
    p.add_argument("--compact-mb", type=float, default=COMPACT_MB, metavar="N",
                   help=f"with --compact: a file above this size is left out of the compact ZIP, a preview picture "
                        f"excepted (default {COMPACT_MB:g})")
    p.add_argument("--include-large", action="store_true",
                   help="put every file into the ZIP: also the large ones and those in working folders ("
                        + ", ".join(WORK_FOLDERS) + ")")
    return p


def main(argv=None):
    """The script: exit 0 done, 2 a stop (one sentence on stderr after 'error: ')."""
    args = _parser().parse_args(argv)
    info = {}
    try:
        if args.notes and not Path(args.notes).is_file():
            raise ReportError(f"The notes file {args.notes} does not exist.")
        paths = build(args.root, args.title, args.notes, args.max_mb, args.name, not args.no_zip,
                      args.include_large, args.large_mb, info, args.compact, args.compact_mb)
    except (ReportError, OSError, zipfile.LargeZipFile) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    page = paths[0].resolve()
    print(f"summary page: {page} ({_size(page.stat().st_size)}, {info['figures']} figures inside)")
    if not args.no_zip:
        archive = paths[1].resolve()
        print(f"full results: {archive} ({_size(archive.stat().st_size)}, {info['files_in_zip']} files)")
    small = info.get("compact")
    if small:
        print(f"compact results: {small['path'].resolve()} ({_size(small['bytes'])}, {small['files']} files; "
              f"{_n(small['left'], 'file')} of the full ZIP ({_size(small['left_bytes'])}) left out and named in "
              f"its {MANIFEST_NAME}). Give this one when the results are to be shared or hosted.")
    also = paths[1 if args.no_zip else 2:]
    if also:
        print("also written: " + ", ".join(str(p.resolve()) for p in also))
    if not args.no_zip:
        print("Hand over the first two files, by these full paths. Nothing was uploaded.")
    for n in info["kept"]:
        print(f"warning: the results folder holds a file {n} that report.py did not write; it was left as it is "
              f"(the page to view is {paths[0].name}).", file=sys.stderr)
    for n in info["lost_notes"]:
        print(f"warning: {SL.NOTES_NAME} has a note for step {n}, but the log has no step {n}; the note is shown at "
              "the end of the page.", file=sys.stderr)
    notes_file = args.notes or os.path.join(args.root, SL.NOTES_NAME)
    if info["no_notes"] and len(info["no_notes"]) == info["steps"]:
        print(f"note: no step has a '## Step N' text in {notes_file}; write the short finding of each step there "
              "and run report.py again.")
    elif info["no_notes"]:
        print(f"note: no '## Step N' text in the notes for step{'s' if len(info['no_notes']) != 1 else ''} "
              f"{', '.join(str(n) for n in info['no_notes'])}.")
    if info["rules"] != "notes" and info["rules_scripts"]:
        shown = [f"{path} of step {n}" for n, path in info["rules_tables"]]
        print(f"note: {notes_file} has " + (f"nothing under its heading '{info['rules_head']}'" if info["rules_head"]
                                            else f"no '## {RULES_HEAD}' section")
              + f", and this session ran {' and '.join(info['rules_scripts'])}. Write there a short list: each rule "
              f"that decided which Datasets were used, where it came from ({RULES_KINDS}), and how many Datasets it "
              "left out; then run report.py again."
              + (f" Until then the page shows the table {shown[0]} in its place." if len(shown) == 1 else
                 f" Until then the page shows the tables {', '.join(shown[:-1])} and {shown[-1]} in their place." if shown else ""))
    size = info.get("size")
    if size and size.get("no_pillow"):
        w, hidden = size["working"], info["not_shown"] - len(size["dropped"]) - size["working"]
        print(f"note: at their usual size the figures would make the page larger than {args.max_mb:g} MB, and "
              "without the Python package Pillow no picture can be made smaller here"
              + (f": the {_n(w, 'working picture')} {'is' if w == 1 else 'are'} only named" if w else "")
              + (f"; {_n(len(size['dropped']), 'more figure')} {'is' if len(size['dropped']) == 1 else 'are'} "
                 "left off" if size["dropped"] else "")
              + (f"; {_n(hidden, 'figure')} above {FIGURE_BYTES / 1e6:g} MB {'is' if hidden == 1 else 'are'} not "
                 "shown" if hidden > 0 else "")
              + ". Install Pillow (python3 -m pip install pillow) and run report.py again to see them made smaller.")
    elif size:
        w = size["working"]
        print(f"note: at their usual size the figures would make the page larger than {args.max_mb:g} MB. "
              f"{'Main figures' if w else 'The figures'} are shown at up to {size['result_side']} pixels"
              + (f", working pictures at up to {size['working_side']} pixels" if w and size["working_side"] else
                 f", and the {w} working picture{'s are' if w != 1 else ' is'} not shown, only named" if w else "")
              + (f"; the last {len(size['dropped'])} figure{'s are' if len(size['dropped']) != 1 else ' is'} not "
                 "shown either" if size["dropped"] else "") + ". The top of the page says so.")
    elif info["not_shown"] and not has_pillow():
        print(f"note: {info['not_shown']} figure{'s are' if info['not_shown'] != 1 else ' is'} not shown on the "
              f"page: without the Python package Pillow a file above {FIGURE_BYTES / 1e6:g} MB cannot be made "
              "smaller here. Install Pillow (python3 -m pip install pillow) and run report.py again.")
    elif info["not_shown"]:
        print(f"note: {info['not_shown']} figure{'s are' if info['not_shown'] != 1 else ' is'} too large to show "
              "on the page; the page names each one and says where the file is.")
    if info.get("stand_ins"):
        n = info["stand_ins"]
        forms = info.get("stand_forms") or ["a preview"]
        what = ("a preview or the picture without its frame" if len(forms) > 1 else
                ("its preview" if n == 1 else "their previews") if forms[0] == "a preview" else
                "the picture without its frame" if n == 1 else "the pictures without their frames")
        print(f"note: {_n(n, 'figure')} {'is' if n == 1 else 'are'} too large to put into the page (above "
              f"{PIXELS_CAP / 1e6:g} million pixels, or a file that could not be read): the page shows "
              f"{what} in {'its' if n == 1 else 'their'} place and says where the full picture is.")
    if info["page_bytes"] > args.max_mb * 1024 * 1024:
        print(f"warning: the page is {_size(info['page_bytes'])}, above {args.max_mb:g} MB, although it holds no "
              "picture that could be left off: its text and tables alone are that large.", file=sys.stderr)
    for path, numbers in (info.get("scripts_missing") or {}).items():
        print(f"warning: step{'s' if len(numbers) != 1 else ''} {_step_list(numbers)} "
              f"{'were' if len(numbers) != 1 else 'was'} made by a script that is not in "
              f"{'the results folder' if args.no_zip else 'the ZIP'}: {path}. Save a script of your own that makes "
              "a step inside the results folder (not in a folder named " + ", ".join(WORK_FOLDERS[:-1]) +
              f" or {WORK_FOLDERS[-1]}), then run report.py again; the page says which steps cannot be made again.",
              file=sys.stderr)
    if info["failed"]:
        print(f"note: {info['failed']} run{'s' if info['failed'] != 1 else ''} failed after writing files; "
              "they are listed at the end of the page and are not steps.")
    if info.get("names_back"):
        one = info["names_back"] == 1
        print(f"note: this folder is an unpacked results ZIP: {_n(info['names_back'], 'file')} had "
              f"{'its' if one else 'their'} folder's name in front and {'was' if one else 'were'} given back the "
              f"name the log has ({MANIFEST_NAME} lists both names).")
    if info.get("gone"):
        print(f"warning: {_n(info['gone'], 'file')} that the log lists {'is' if info['gone'] == 1 else 'are'} no "
              "longer in the results folder; the page names each as \"no longer there\" and cannot show it. Run "
              "report.py on the folder the steps wrote into.", file=sys.stderr)
    if info["renamed"]:
        print(f"note: some file names are used in more than one folder; in the ZIP {_n(info['renamed'], 'file')} "
              f"{'has' if info['renamed'] == 1 else 'have'} {'its' if info['renamed'] == 1 else 'their'} folder's "
              f"name in front, so no two files share a name ({MANIFEST_NAME} lists both names).")
    if info["same"]:
        print("warning: these file names are still shared inside the ZIP: " + ", ".join(info["same"]) + ".",
              file=sys.stderr)
    if info["left"]:
        size = sum(x["size"] for x in info["left"])
        print(f"note: {_n(len(info['left']), 'file')} ({_size(size)}) {'was' if len(info['left']) == 1 else 'were'} "
              "left out of the ZIP: files above "
              f"{args.large_mb:g} MB and files in working folders. {MANIFEST_NAME} names them; --include-large puts "
              "them in.")
    for words in info["problems"]:
        print(f"warning: the page is not one file that opens anywhere: {words}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
