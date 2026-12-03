#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order: one local page built from the
#   log of the runs). Transform: author. See PROVENANCE.tsv.
"""report — one page of the results, in the order they were made.

    python3 cartoagent_lite/report.py results [--title TEXT] [--notes FILE] [--max-mb N]

It reads results.log.jsonl in the results folder (session_log writes one line there per run of a lite script) and
writes two files into that folder:

    index.html   one file that holds everything: the title, the Datasets, a contents list, then every step in
                 order with its number and title, each figure (the PNG is inside the file, so the page can be
                 downloaded and opened anywhere), the text of the figure's caption file under it, the first rows
                 of each small table, the printed text of a step that only prints, the other files with their
                 paths, and the command line in a block that opens on a click. Light and dark mode. The page
                 loads nothing from the network and runs no script. It is a local file: nothing is uploaded.
    index.md     the same content as Markdown, with the figures as links to the files beside it.

The script only lays out. The words of judgement are the agent's: they are read from a notes file
(default <results folder>/notes.md), which is plain Markdown:

    # A title for the page            (optional; --title wins)

    The overall summary: any text before the first "## " heading.

    ## Step 2
    What step 2 shows, in a few sentences.

    ## Not verified
    Any other "## " heading is shown at the end of the page with its text.

Run it again after a new step or a change of the notes: the two files are written anew, and a second run without
changes writes the same bytes. When the figures together are larger than --max-mb (default 25), smaller previews
go into the page and the page says so; the full files stay at the paths shown.

A file that a later step wrote again (two runs into one folder without --step) is shown at the later step only.
"""

import argparse
import base64
import csv
import gzip
import html
import io
import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script invocation: put the cartoagent-lite folder on sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cartoagent_lite import session_log as SL  # noqa: E402

MAX_MB = 25.0
TABLE_BYTES = 2_000_000              # a larger table is listed with its path, not shown
TABLE_ROWS, TABLE_COLS, CELL_CHARS = 8, 12, 60
TABLES_SHOWN = 4                     # per step; the others are listed
FIGURES_SHOWN = 12                   # per step; the others are listed
TEXT_LINES = 60                      # of a printed text
MARKDOWN_BYTES = 40_000              # a larger Markdown file of a step is listed, not shown
PREVIEW_SIDES = (1400, 900, 600)     # the longer side of a preview, tried in this order
SHOWN_AS_PICTURE = (".png", ".jpg", ".jpeg", ".gif")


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
            if re.match(r"^(https?://|#)", url):
                out.append(f'<a href="{html.escape(url)}" rel="noreferrer">{inline_html(m.group(5))}</a>')
            else:                                   # a path: shown, not linked (the page may be moved)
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
    """The notes file: {'title', 'summary', 'steps': {number: text}, 'more': [(heading, text)]}."""
    notes = {"title": None, "summary": "", "steps": {}, "more": []}
    if not path or not Path(path).is_file():
        return notes
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    parts = re.split(r"(?m)^##[ \t]+(.+?)[ \t]*$", text)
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


def build_steps(root, entries, notes):
    """What the page shows for each entry of the log, read from the files as they are now."""
    root = Path(root)
    last_writer = {}
    for e in entries:
        for f in e.get("files", []):
            last_writer[f["path"]] = e["step"]
    steps = []
    for e in entries:
        files = [dict(f, name=f["path"].rsplit("/", 1)[-1]) for f in e.get("files", [])]
        again = sorted({last_writer[f["path"]] for f in files if last_writer[f["path"]] != e["step"]})
        mine = [f for f in files if last_writer[f["path"]] == e["step"]]
        for f in mine:
            f["there"] = (root / f["path"]).is_file()
            f["size"] = (root / f["path"]).stat().st_size if f["there"] else 0
        there = [f for f in mine if f["there"]]
        pictures = [f for f in there if f["kind"] == "figure" and f["name"].lower().endswith(SHOWN_AS_PICTURE)]
        made = {f["name"][:-len(".figure.png")] for f in pictures if f["name"].lower().endswith(".figure.png")}
        # <x>.png beside <x>.figure.png is the bare picture of the same thing: listed, not shown twice
        pictures = [f for f in pictures if f["name"].rsplit(".", 1)[0] not in made]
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
            g["text"] = _without_title((root / g["caption"]["path"]).read_text(encoding="utf-8", errors="replace"),
                                       e.get("title")) if g["caption"] else ""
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
                texts.append((f, "markdown", (root / f["path"]).read_text(encoding="utf-8", errors="replace")))
            elif f["kind"] == "text" and f["name"].lower().endswith(".md") and f["size"] <= MARKDOWN_BYTES:
                texts.append((f, "markdown", (root / f["path"]).read_text(encoding="utf-8", errors="replace")))
            elif f["kind"] == "text" and f["name"].lower().endswith(".txt"):
                with open(root / f["path"], encoding="utf-8", errors="replace") as fh:
                    lines = fh.read().splitlines()
                more = len(lines) - TEXT_LINES
                texts.append((f, "plain", "\n".join(lines[:TEXT_LINES]) +
                              (f"\n… {more} more lines in the file" if more > 0 else "")))
        steps.append({"entry": e, "note": notes["steps"].get(e["step"], ""), "groups": groups, "tables": tables,
                      "texts": texts, "files": mine, "again": again})
    return steps


def _data_uri(path, side=None):
    """The picture as a data address; with `side`, a preview whose longer side is at most that many pixels."""
    data = Path(path).read_bytes()
    kind = {"png": "png", "jpg": "jpeg", "jpeg": "jpeg", "gif": "gif"}[str(path).rsplit(".", 1)[-1].lower()]
    if side:
        try:
            from PIL import Image
            with Image.open(io.BytesIO(data)) as im:
                if max(im.size) > side:
                    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                    im.thumbnail((side, side))
                    buf = io.BytesIO()
                    im.save(buf, format="PNG", optimize=True)
                    data, kind = buf.getvalue(), "png"
        except Exception:                          # no Pillow, or a picture it cannot read: the file as it is
            pass
    return f"data:image/{kind};base64," + base64.b64encode(data).decode("ascii")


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
section.step { border-top: 2px solid var(--line); margin-top: 2.2rem; padding-top: 1.1rem; }
.note { border-left: 4px solid var(--link); padding: .1rem .9rem; margin: .7rem 0 1rem; background: var(--panel);
  border-radius: 0 6px 6px 0; }
figure { margin: 1.2rem 0 1.6rem; }
figure img { display: block; max-width: 100%; height: auto; background: #ffffff; border: 1px solid var(--line);
  border-radius: 4px; margin-bottom: .5rem; }
.label { font-weight: 600; margin: .2rem 0; }
.label code { font-weight: 400; }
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


def _meta(e):
    what = e.get("script", "")
    if e.get("command"):
        what += f" {e['command']}"
    where = "the results folder" if e.get("folder") in (".", "", None) else e["folder"] + "/"
    when = str(e.get("time", "")).replace("T", " ")[:16]
    return what, where, when


def _files_line(f):
    state = _size(f["size"]) if f["there"] else "no longer there"
    return f["path"], f"{f['kind']}, {state}"


def page_title(root, notes, title):
    return title or notes["title"] or f"Results in order: {Path(root).resolve().name}"


def datasets_of(entries):
    found = []
    for e in entries:
        for d in e.get("datasets") or []:
            if d not in found:
                found.append(d)
    return found


def render_html(root, entries, notes, title=None, max_mb=MAX_MB):
    steps = build_steps(root, entries, notes)
    root = Path(root)
    figures = [f for s in steps for g in s["groups"] for f in g["figures"]]
    limit = max_mb * 1024 * 1024
    side = None
    if sum(f["size"] for f in figures) * 4 / 3 > limit:
        for side in PREVIEW_SIDES:
            if sum(len(_data_uri(root / f["path"], side)) for f in figures) <= limit:
                break
    name = page_title(root, notes, title)
    o = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         f"<title>{_esc(name)}</title>", f"<style>\n{CSS}\n</style>", "</head>", "<body>",
         '<header class="top">', f"<h1>{_esc(name)}</h1>"]
    ds = datasets_of(entries)
    if ds:
        o.append(f"<p class=\"meta\">Dataset{'s' if len(ds) > 1 else ''}</p><ul>" +
                 "".join(f"<li><code>{_esc(d)}</code></li>" for d in ds) + "</ul>")
    o.append(f'<p class="meta">{len(steps)} step{"s" if len(steps) != 1 else ""}, in the order they were run. '
             f"File paths start at the folder that holds this page.</p>")
    if side:
        o.append(f'<p class="note">The figures together are larger than {max_mb:g} MB, so this page holds smaller '
                 f"previews (at most {side} pixels on the longer side). The full pictures are the files at the "
                 "paths shown.</p>")
    o.append("</header>")
    if notes["summary"]:
        o.append('<section class="summary"><h2>Summary</h2>' + markdown_html(notes["summary"]) + "</section>")
    o.append('<nav><strong>Contents</strong><ol>')
    for s in steps:
        e = s["entry"]
        o.append(f'<li><a href="#step-{e["step"]}">{_esc(_step_title(e))}</a></li>')
    for k, (heading, _) in enumerate(notes["more"], 1):
        o.append(f'<li><a href="#more-{k}">{_esc(heading)}</a></li>')
    o.append("</ol></nav>")
    for s in steps:
        e = s["entry"]
        what, where, when = _meta(e)
        o.append(f'<section class="step" id="step-{e["step"]}">')
        o.append(f"<h2>{_esc(_step_title(e))}</h2>")
        o.append(f'<p class="meta"><code>{_esc(what)}</code> · {_esc(when)} · files in <code>{_esc(where)}</code></p>')
        if s["note"]:
            o.append('<div class="note">' + markdown_html(s["note"], top=4) + "</div>")
        if s["again"]:
            o.append('<p class="meta">Files of this step were written again in step '
                     f"{', '.join(str(n) for n in s['again'])}; they are shown there.</p>")
        k = 0
        for g in s["groups"]:
            o.append("<figure>")
            for f in g["figures"]:
                k += 1
                o.append(f'<p class="label">Figure {e["step"]}.{k} <code>{_esc(f["path"])}</code></p>')
                o.append(f'<img alt="Figure {e["step"]}.{k}: {html.escape(f["name"])}" '
                         f'src="{_data_uri(root / f["path"], side)}">')
            if g["listed"]:
                o.append(f'<p class="meta">{len(g["listed"])} more pictures of this step are not shown; '
                         "they are in the list of files below.</p>")
            if g["text"]:
                o.append("<figcaption>" + markdown_html(g["text"], top=4) + "</figcaption>")
            o.append("</figure>")
        for f, kind, text in s["texts"]:
            if kind == "plain":
                o.append(f'<p class="label">Printed by the script <code>{_esc(f["path"])}</code></p>')
                o.append(f"<pre>{_esc(text)}</pre>")
            else:
                o.append(f'<details><summary>{_esc(f["name"])} (<code>{_esc(f["path"])}</code>)</summary>'
                         + markdown_html(text, top=4) + "</details>")
        for f, (header, rows, n_rows, n_cols) in s["tables"]:
            more = f", {min(n_cols, TABLE_COLS)} of {n_cols} columns" if n_cols > TABLE_COLS else ""
            o.append(f'<p class="label">Table <code>{_esc(f["path"])}</code></p>')
            o.append(f'<p class="meta">the first {min(n_rows, TABLE_ROWS)} of {n_rows} rows{more}</p>')
            o.append(table_html(header, rows, markdown=False))
        if s["files"]:
            o.append(f'<details><summary>All {len(s["files"])} files of this step</summary><ul class="files">')
            for f in s["files"]:
                path, words = _files_line(f)
                o.append(f"<li><code>{_esc(path)}</code> <span>{_esc(words)}</span></li>")
            if e.get("files_in_all"):
                o.append(f"<li><span>and {e['files_in_all'] - len(e['files'])} more files in the folder</span></li>")
            o.append("</ul></details>")
        o.append('<details><summary>Command</summary><pre class="wrap">' + _esc(e.get("command_line", "")) +
                 "</pre></details>")
        o.append("</section>")
    for k, (heading, body) in enumerate(notes["more"], 1):
        o.append(f'<section class="step" id="more-{k}"><h2>{_esc(heading)}</h2>' + markdown_html(body) +
                 "</section>")
    o += ["</body>", "</html>", ""]
    return "\n".join(o)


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


def render_markdown(root, entries, notes, title=None):
    steps = build_steps(root, entries, notes)
    o = [f"# {page_title(root, notes, title)}", ""]
    ds = datasets_of(entries)
    if ds:
        o += [f"Dataset{'s' if len(ds) > 1 else ''}:", ""] + [f"- `{d}`" for d in ds] + [""]
    o += [f"{len(steps)} step{'s' if len(steps) != 1 else ''}, in the order they were run. File paths start at the "
          "folder that holds this page. The same content with the figures inside one file: `index.html`.", ""]
    if notes["summary"]:
        o += ["## Summary", "", notes["summary"], ""]
    o += ["## Contents", ""] + [f"- {_step_title(s['entry'])}" for s in steps] + \
         [f"- {h}" for h, _ in notes["more"]] + [""]
    for s in steps:
        e = s["entry"]
        what, where, when = _meta(e)
        o += [f"## {_step_title(e)}", "", f"`{what}` · {when} · files in `{where}`", ""]
        if s["note"]:
            o += [_lower_headings(s["note"]), ""]
        if s["again"]:
            o += [f"Files of this step were written again in step {', '.join(str(n) for n in s['again'])}; they are "
                  "shown there.", ""]
        k = 0
        for g in s["groups"]:
            for f in g["figures"]:
                k += 1
                o += [f"**Figure {e['step']}.{k}** `{f['path']}`", "",
                      f"![Figure {e['step']}.{k}](<{f['path']}>)", ""]
            if g["text"]:
                o += [_lower_headings(g["text"]), ""]
        for f, kind, text in s["texts"]:
            if kind == "plain":
                o += [f"Printed by the script (`{f['path']}`):", "", "```", text, "```", ""]
            else:
                o += [f"Text of `{f['path']}`:", "", _lower_headings(text.strip()), ""]
        for f, (header, rows, n_rows, n_cols) in s["tables"]:
            more = f", {min(n_cols, TABLE_COLS)} of {n_cols} columns" if n_cols > TABLE_COLS else ""
            o += [f"**Table** `{f['path']}` (the first {min(n_rows, TABLE_ROWS)} of {n_rows} rows{more})", "",
                  "| " + " | ".join(_md_cell(c) for c in header) + " |", "|" + " --- |" * len(header)]
            o += ["| " + " | ".join(_md_cell(c) for c in r + [""] * (len(header) - len(r))) + " |" for r in rows]
            o.append("")
        if s["files"]:
            o += ["Files of this step:", ""]
            o += ["- `{}` ({})".format(*_files_line(f)) for f in s["files"]]
            o.append("")
        o += ["Command:", "", "```", e.get("command_line", ""), "```", ""]
    for heading, body in notes["more"]:
        o += [f"## {heading}", "", body, ""]
    return "\n".join(o).rstrip("\n") + "\n"


def build(root, title=None, notes_file=None, max_mb=MAX_MB):
    """Write index.html and index.md into the results folder; returns their paths."""
    root = Path(root)
    entries = SL.read_log(root)
    if not entries:
        raise ReportError(f"There is no {SL.LOG_NAME} with a step in {root}: give the results folder that holds it "
                          "(a lite script writes it there when it is run).")
    notes = read_notes(notes_file or root / SL.NOTES_NAME)
    page, text = root / "index.html", root / "index.md"
    page.write_text(render_html(root, entries, notes, title, max_mb), encoding="utf-8")
    text.write_text(render_markdown(root, entries, notes, title), encoding="utf-8")
    return [page, text]


def _parser():
    p = argparse.ArgumentParser(description="One local page of the results in the order they were made: "
                                            "index.html (one file, figures inside) and index.md.")
    p.add_argument("root", nargs="?", default=SL.DEFAULT_ROOT, metavar="RESULTS",
                   help=f"the results folder that holds {SL.LOG_NAME} (default {SL.DEFAULT_ROOT})")
    p.add_argument("--title", metavar="TEXT", help="the title of the page (default: the first '# ' line of the "
                                                   "notes file, else the folder's name)")
    p.add_argument("--notes", metavar="FILE", help=f"the notes file with the summary and a '## Step N' part per "
                                                   f"step (default <RESULTS>/{SL.NOTES_NAME})")
    p.add_argument("--max-mb", type=float, default=MAX_MB, metavar="N",
                   help=f"above this size of all figures, smaller previews go into the page (default {MAX_MB:g})")
    return p


def main(argv=None):
    """The script: exit 0 done, 2 a stop (one sentence on stderr after 'error: ')."""
    args = _parser().parse_args(argv)
    try:
        if args.notes and not Path(args.notes).is_file():
            raise ReportError(f"The notes file {args.notes} does not exist.")
        paths = build(args.root, args.title, args.notes, args.max_mb)
    except (ReportError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    for p in paths:
        print(p.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
