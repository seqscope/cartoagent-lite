# Provenance: ported 2026-11-28 from cartoagent/plotting.py (cartoagent, Apache-2.0) at
#   26b996937491e5cc1a30452ecc20cb24cb23ffa6; the names below moved word for word (cartoagent now takes them from
#   here through cartoagent/lite.py). MISSING_HEX and save_figure are new. add_axes_mm, renderer and swatch_edge
#   (_swatch_edge) moved from cartoagent/plotting.py at 5aa9141 (2026-12-01). The page (set_page, page, paged) is
#   new (2026-12-15). Transform: port. See PROVENANCE.tsv.
"""figstyle — the figure style and the small drawing helpers several plots share (matplotlib, numpy).

Conventions: sizes in mm (`mm(w, h)` -> inches); fonts 6-7 pt Arial (Helvetica, then Liberation Sans and DejaVu
Sans as fallback); PDFs embed TrueType (fonttype 42) so text stays editable; PNGs are 300 dpi.
Dot plots: colour = log2 enrichment (diverging, centred at 0), dot area = share; see `dot_matrix`.
Label text (`label_text`): K, name, K:name, or for label groups members:name ('10, 37 Macrophage') and
'name (members)', with an optional cap on the member list ('+n') and gene lists in parentheses cut to N genes.

This module does not choose a matplotlib backend and does not import pyplot at import time; `style` writes
matplotlib.rcParams (the object pyplot's rcParams is). `save_figure` is a plain save into one folder.

The page: a figure is saved on a light page (white, the default) or a dark one (black); `set_page` chooses it and
`paged` prepares a figure for a save. A figure is always drawn as for a white page. On a dark page, only while it
is saved, its neutral colours (white, black and greys) get the opposite lightness, so that text, axes, ticks,
frames and outlines read on black. Images, colour meshes, the faces of dots, bars and colour chips, every
saturated colour, and what is drawn on top of a map keep their colours. See `paged` for the rules.
"""

import re
from contextlib import contextmanager
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D

MM = 1 / 25.4
FONT_SIZE = 6.5
FONTS = ("Arial", "Helvetica", "Liberation Sans", "DejaVu Sans")
OTHER_COLOR = "#a6a6a6"     # lumped labels
MASK_COLOR = "#f2f2f2"      # masked heatmap cells
MISSING_HEX = "#808080"     # a label without a colour
INK = "#222222"
MUTED = "#666666"
DIV_CMAP = "RdBu_r"         # polarity: blue - light - red, centred at 0
MEMBER_MODES = ("members:name", "name (members)")   # label groups: '10, 37 Macrophage', 'Macrophage (10, 37)'
LABEL_MODES = ("K", "name", "K:name") + MEMBER_MODES


def cmap(name, bad=MASK_COLOR):
    """Named colormap with NaN/masked cells drawn in `bad`."""
    return matplotlib.colormaps[name].with_extremes(bad=bad)


def mm(w, h=None):
    """mm -> inches; mm(w, h) -> (w_in, h_in) for figsize."""
    return w * MM if h is None else (w * MM, h * MM)


def pick_font(candidates=FONTS):
    """First installed font family of `candidates` (DejaVu Sans always exists)."""
    for f in candidates:
        try:
            font_manager.findfont(font_manager.FontProperties(family=f), fallback_to_default=False)
            return f
        except Exception:  # noqa: BLE001 - matplotlib raises ValueError or its own error
            continue
    return "DejaVu Sans"


_STYLED = [FONT_SIZE]        # the font size of the last style() call: figure() keeps it


def style(font_size=FONT_SIZE):
    """Apply the figure rcParams (idempotent). Returns the chosen font family. The font size given is the one
    every figure() made afterwards has, until the next call (a command calls style once, with its --font-size)."""
    fam = pick_font()
    _STYLED[0] = font_size
    small = max(font_size - 0.5, 5)
    matplotlib.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": [fam, "DejaVu Sans"],
        "font.size": font_size, "axes.titlesize": font_size + 0.5, "axes.labelsize": font_size,
        "xtick.labelsize": small, "ytick.labelsize": small, "legend.fontsize": small,
        "legend.title_fontsize": font_size, "figure.titlesize": font_size + 1,
        "axes.linewidth": 0.5, "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "axes.titleweight": "bold",
        "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2,
        "ytick.major.size": 2, "xtick.major.pad": 1.5, "ytick.major.pad": 1.5,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titlepad": 3,
        "axes.labelpad": 2, "legend.frameon": False, "legend.handlelength": 1.0,
        "legend.handleheight": 0.8, "legend.handletextpad": 0.4, "legend.borderaxespad": 0,
        "legend.borderpad": 0, "legend.labelspacing": 0.25, "legend.columnspacing": 0.8,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "savefig.dpi": 300, "figure.dpi": 300,  # layout measures text at the output dpi
        "image.interpolation": "none",
        "lines.linewidth": 0.75, "patch.linewidth": 0.3,
    })
    return fam


def save_figure(fig, prefix, dpi=300, formats=("png", "pdf"), creator="cartoagent-lite", close=True):
    """Save <prefix>.<fmt> for each format (on the page of `set_page`: white by default; the tight box with a
    0.02 in margin; the PDF's Creator is `creator`). Makes the parent folder; closes the figure unless close=False.
    Returns the paths."""
    Path(prefix).parent.mkdir(parents=True, exist_ok=True)
    paths = []
    with paged(fig) as bg:
        for fmt in formats:
            p = Path(f"{prefix}.{fmt}")
            fig.savefig(p, dpi=dpi, facecolor=bg, bbox_inches="tight", pad_inches=0.02,
                        metadata={"Creator": creator} if fmt == "pdf" else None)
            paths.append(str(p))
    if close:
        import matplotlib.pyplot as plt
        plt.close(fig)
    return paths


# ---------------------------------------------------------------- the page: light (white) or dark (black)

PAGES = ("light", "dark")
PAGE_COLORS = {"light": "white", "dark": "black"}     # the savefig facecolor of each page
NEUTRAL_SPREAD = 0.03       # a colour is neutral when its red, green and blue differ by at most this (of 1)
FACE_ALPHA = 0.5            # a filled patch is the background of a text on it when its face is at least this opaque
_PAGE = ["light"]           # the page of the figures saved from now on
_PAGED = "_cartoagent_lite_paged"     # set on a figure while a `paged` block holds it


def set_page(name):
    """Choose the page of every figure saved from now on: 'light' (white, the default) or 'dark' (black).
    Returns the page before, to set it back."""
    if name not in PAGES:
        raise ValueError(f"unknown page {name!r} ({', '.join(PAGES)})")
    before, _PAGE[0] = _PAGE[0], name
    return before


def page():
    """The page of the figures saved now: 'light' or 'dark'."""
    return _PAGE[0]


def opposite(color):
    """The same colour with the opposite lightness when it is neutral (white, black or a grey: its red, green and
    blue differ by at most NEUTRAL_SPREAD), as an RGBA tuple: black -> white, #222222 -> #dddddd, #555555 ->
    #aaaaaa. None for a saturated colour, for a colour that is not drawn ('none', alpha 0) and for what is not
    one colour."""
    try:
        r, g, b, a = matplotlib.colors.to_rgba(color)
    except (ValueError, TypeError):
        return None
    if a == 0 or max(r, g, b) - min(r, g, b) > NEUTRAL_SPREAD:
        return None
    return (1.0 - r, 1.0 - g, 1.0 - b, a)


def _is_map(a):
    """True for what counts as a map: an image or a colour mesh (a heatmap, the strip of a colour bar)."""
    from matplotlib.collections import QuadMesh
    from matplotlib.image import _ImageBase
    return isinstance(a, (_ImageBase, QuadMesh))


def _finite_box(box):
    return box is not None and bool(np.all(np.isfinite(box.extents))) and box.width >= 0 and box.height >= 0


def _drawn_box(a, rend):
    """The box (display units) of the part of an artist that is drawn: its extent, cut to its clip box when it is
    clipped (a child of an axes is cut to the axes). None when nothing of it is drawn or the box is not known."""
    from matplotlib.collections import Collection
    from matplotlib.transforms import Bbox
    ax = getattr(a, "axes", None)
    try:
        if isinstance(a, Collection) and ax is not None:
            box = ax.transData.transform_bbox(a.get_datalim(ax.transData))
        else:
            box = a.get_window_extent(rend)
    except Exception:  # noqa: BLE001 - an artist that cannot say where it is
        box = None
    clip = a.get_clip_box() if a.get_clip_on() else None
    if not _finite_box(box):                # e.g. a collection placed in axes units: where its axes are
        box = clip if clip is not None else (ax.bbox if ax is not None else None)
        if not _finite_box(box):
            return None
    if clip is not None and _finite_box(clip):
        box = Bbox.intersection(Bbox(box.get_points()), Bbox(clip.get_points()))
    return box


def _on_map(box, maps, skip=None):
    """True when the centre of `box` lies on one of the map boxes (those of the axes `skip` left out)."""
    if box is None:
        return False
    x, y = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
    return any(m.x0 - 0.5 <= x <= m.x1 + 0.5 and m.y0 - 0.5 <= y <= m.y1 + 0.5
               for owner, m in maps if skip is None or owner is not skip)


def _inside_map(box, maps, skip):
    """True when the whole of `box` lies inside a map box of another axes than `skip` (1 pixel of slack)."""
    return any(owner is not skip and m.x0 - 1 <= box.x0 and box.x1 <= m.x1 + 1 and m.y0 - 1 <= box.y0
               and box.y1 <= m.y1 + 1 for owner, m in maps)


def _has_face(q):
    """True for a patch whose face is the background of a text on it: filled, and at least FACE_ALPHA opaque (a
    faint band over a plot, such as a shaded range, is not: the page shows through it)."""
    return bool(q.get_fill()) and matplotlib.colors.to_rgba(q.get_facecolor())[3] >= FACE_ALPHA


def _faces(fig, rend):
    """[(patch, box)]: the filled patches that keep their face on a dark page (bars, the bands of a flow chart,
    colour chips drawn in axes or on the figure), with their boxes in display units."""
    from matplotlib.patches import FancyArrowPatch
    out = []

    def add(patches):
        for q in patches:
            if not q.get_visible() or isinstance(q, FancyArrowPatch) or not _has_face(q):
                continue
            try:
                box = q.get_window_extent(rend)
            except Exception:  # noqa: BLE001
                continue
            if _finite_box(box):
                out.append((q, box))

    def walk(ax):
        if ax.get_visible():
            add(ax.patches)
            for child in ax.child_axes:
                walk(child)

    for ax in fig.axes:
        walk(ax)
    add(fig.patches)
    return out


def _on_face(box, faces):
    """True when the centre of `box` lies on one of the filled patches (on its shape, not only in its box)."""
    if box is None:
        return False
    x, y = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
    for q, b in faces:
        if b.x0 <= x <= b.x1 and b.y0 <= y <= b.y1:
            try:
                if q.contains_point((x, y), radius=0):
                    return True
            except Exception:  # noqa: BLE001
                continue
    return False


class _Swap:
    """The neutral colours of a figure swapped for a dark page, and put back. Every artist that is changed is
    kept with a copy of its attributes from before, so `restore` gives the figure exactly as it was."""

    def __init__(self):
        self.kept = {}          # id -> (artist, its attributes before)
        self.faces = []         # the filled patches that keep their face (_faces): a text on one keeps its colour
        self.seen = set()       # ids of the artists looked at: none is swapped twice

    def _keep(self, a):
        if id(a) not in self.kept:
            self.kept[id(a)] = (a, dict(vars(a)))

    def restore(self):
        for a, before in self.kept.values():
            d = vars(a)
            d.clear()
            d.update(before)
        self.kept = {}

    def stays(self, a, maps, rend):
        """True for a piece that keeps its colours: one on a map, or a text on a bar or another filled patch."""
        from matplotlib.text import Text
        box = _drawn_box(a, rend)
        return _on_map(box, maps) or (isinstance(a, Text) and _on_face(box, self.faces))

    def _set(self, a, getter, setter):
        new = opposite(getter())
        if new is not None:
            self._keep(a)
            setter(new)

    def patch(self, a, ink=False):
        """A patch: its edge is ink; its face is a colour of its own (a bar, a colour chip) unless `ink` (a frame:
        the background of axes, of a legend or of a text box; an arrow; a scale bar)."""
        self._set(a, a.get_edgecolor, a.set_edgecolor)
        if ink:
            self._set(a, a.get_facecolor, a.set_facecolor)

    def line(self, a):
        """A line: its colour and the edge of its markers are ink; the face of its markers is a colour of its own
        (a dot, a colour chip), so a face that followed the line colour is kept as it was. Markers with no face
        (x, +) are all edge: ink."""
        marker = a.get_marker() not in (None, "", " ", "None", "none")
        if marker and getattr(a, "_markeredgecolor", None) != "auto":
            self._set(a, a.get_markeredgecolor, a.set_markeredgecolor)
        faced = marker and a.get_fillstyle() != "none" and a._marker.is_filled()
        if faced and a.get_linestyle() in ("None", "none", "", " "):
            return                      # dots only: the line colour draws nothing but their faces
        new = opposite(a.get_color())
        if new is None:
            return
        self._keep(a)
        if marker and getattr(a, "_markerfacecolor", None) == "auto":
            a.set_markerfacecolor(a.get_color())
        a.set_color(new)

    def collection(self, a):
        """A collection (scatter dots, polygons, a set of lines): the neutral edge colours are ink; the faces
        keep their colours. An edge that follows the face or a colour scale is left alone."""
        if isinstance(getattr(a, "_edgecolors", None), str) or getattr(a, "_edge_is_mapped", False):
            return
        edge = np.array(a.get_edgecolor(), dtype=float)
        if edge.ndim != 2 or not len(edge):
            return
        rgb = edge[:, :3]
        neutral = (edge[:, 3] > 0) & (rgb.max(axis=1) - rgb.min(axis=1) <= NEUTRAL_SPREAD)
        if neutral.any():
            self._keep(a)
            edge[neutral, :3] = 1.0 - rgb[neutral]
            a.set_edgecolor(edge)

    def artist(self, a, ink=False):
        """Swap one artist and what it holds. Maps are left alone; axes are done by `axes`."""
        from matplotlib.axes import Axes
        from matplotlib.collections import Collection
        from matplotlib.legend import Legend
        from matplotlib.offsetbox import AnchoredOffsetbox, AnnotationBbox
        from matplotlib.patches import FancyArrowPatch, Patch
        from matplotlib.table import Table
        from matplotlib.text import Text
        if id(a) in self.seen or _is_map(a) or isinstance(a, Axes):
            return
        self.seen.add(id(a))
        if isinstance(a, Text):
            box = a.get_bbox_patch()
            # a text in a box of its own that keeps its face (a saturated one) keeps its colour: it reads on it
            if not (box is not None and box.get_visible() and _has_face(box) and opposite(box.get_facecolor()) is None):
                self._set(a, a.get_color, a.set_color)
            for part in (box, getattr(a, "arrow_patch", None)):
                if part is not None:
                    self.artist(part, ink=True)
        elif isinstance(a, Line2D):
            self.line(a)
        elif isinstance(a, Patch):
            self.patch(a, ink=ink or isinstance(a, FancyArrowPatch))
        elif isinstance(a, Collection):
            self.collection(a)
        elif isinstance(a, Table):
            for cell in a.get_celld().values():     # a cell: its edge is ink; its face may be a colour chip
                self.artist(cell)
                if not _has_face(cell):             # the text of a filled cell reads on its face: kept
                    self.artist(cell.get_text())
                self.seen.add(id(cell.get_text()))
        else:
            if isinstance(a, (Legend, AnchoredOffsetbox, AnnotationBbox)):
                for part in (getattr(a, "legendPatch", None), getattr(a, "patch", None),
                             getattr(a, "arrow_patch", None)):
                    if part is not None:
                        self.artist(part, ink=True)
            # the handles of a legend are colour chips; a patch in another box (a scale bar) is ink
            inside = ink or (isinstance(a, (AnchoredOffsetbox, AnnotationBbox)) and not isinstance(a, Legend))
            for child in a.get_children():
                self.artist(child, ink=inside)

    def _pieces(self, a):
        """The single pieces of a part of a frame: the ticks, tick labels and labels of an axis; else the part."""
        from matplotlib.axis import Axis, Tick
        if isinstance(a, (Axis, Tick)):
            for child in a.get_children():
                yield from self._pieces(child)
        else:
            yield a

    def axes(self, ax, maps, rend):
        """One axes. Its own frame (background, spines, ticks, tick labels, axis labels, titles) is on the page.
        For axes that lie on the map of other axes (an inset, axes laid over a map) the frame is on the map, but
        for the pieces of it that stick out (tick labels beside the map). Everything else in it is taken piece by
        piece: a piece whose drawn box has its centre on a map keeps its colours, and so does a text whose centre
        is on a bar or another filled patch."""
        from matplotlib.axes import Axes
        if id(ax) in self.seen or not ax.get_visible():
            return
        self.seen.add(id(ax))
        frame = [ax.patch, *ax.spines.values(), *ax._axis_map.values(), ax.title, ax._left_title, ax._right_title]
        if not _inside_map(ax.bbox, maps, ax):
            for a in frame:
                self.artist(a, ink=a is ax.patch)
        else:                   # on a map: only what sticks out of it (the tick labels of axes laid over a map)
            for a in frame[1:]:
                for piece in self._pieces(a):
                    if piece.get_visible() and not self.stays(piece, maps, rend):
                        self.artist(piece)
        for a in ax.get_children():
            if any(a is f for f in frame) or _is_map(a) or not a.get_visible():
                continue
            if isinstance(a, Axes):
                self.axes(a, maps, rend)
            elif not self.stays(a, maps, rend):
                self.artist(a)


def _map_boxes(fig, rend):
    """[(axes or None, box)]: the box in display units of every image and colour mesh of the figure, cut to its
    axes."""
    from matplotlib.collections import QuadMesh
    from matplotlib.transforms import Bbox
    maps = []

    def add(ax, a):
        try:
            if isinstance(a, QuadMesh):
                box = ax.transData.transform_bbox(a.get_datalim(ax.transData))
            else:
                box = a.get_window_extent(rend)
        except Exception:  # noqa: BLE001
            return
        if ax is not None and _finite_box(box):
            box = Bbox.intersection(Bbox(box.get_points()), Bbox(ax.bbox.get_points()))
        if _finite_box(box) and box.width > 0 and box.height > 0:
            maps.append((ax, box))

    def walk(ax):
        if not ax.get_visible():
            return
        for a in [*ax.images, *ax.collections]:
            if _is_map(a) and a.get_visible():
                add(ax, a)
        for child in ax.child_axes:
            walk(child)

    for ax in fig.axes:
        walk(ax)
    for im in fig.images:
        if im.get_visible():
            add(None, im)
    return maps


def _swap_neutral(fig):
    """Swap the neutral colours of `fig` for a dark page; returns the _Swap that puts them back."""
    from matplotlib.axes import Axes
    from matplotlib.figure import FigureBase
    if hasattr(fig, "draw_without_rendering"):
        fig.draw_without_rendering()        # the layout as it is saved: axes with a fixed aspect take their place
        rend = fig._get_renderer() if hasattr(fig, "_get_renderer") else fig.canvas.get_renderer()
    else:
        rend = renderer(fig)
    swap = _Swap()

    def walk(parent):
        for a in parent.get_children():
            if a is fig.patch or _is_map(a) or not a.get_visible():
                continue                    # the page itself is the facecolor of the save
            if isinstance(a, Axes):
                swap.axes(a, maps, rend)
            elif isinstance(a, FigureBase):  # a subfigure: its background is a frame, its pieces as the figure's
                swap.artist(a.patch, ink=True)
                walk(a)
            elif not swap.stays(a, maps, rend):
                swap.artist(a)

    try:
        maps = _map_boxes(fig, rend)
        swap.faces = _faces(fig, rend)
        walk(fig)
    except BaseException:
        swap.restore()
        raise
    return swap


@contextmanager
def paged(fig):
    """`with paged(fig) as bg: fig.savefig(path, facecolor=bg)` - save a figure on the page of `set_page`.

    Light page (the default): bg is 'white' and the figure is not touched. Dark page: bg is 'black', and while
    the block is open the neutral colours of the figure (white, black, greys: see `opposite`) have the opposite
    lightness; on leaving it the figure is exactly as before. The rules on a dark page:

    - swapped: the colour of text (titles, labels, tick labels, legend text), of lines and of the edges of marker
      symbols (ticks, grid lines, outlines), the edges of patches and collections (spines, frames, the rim of a
      dot or a bar), and both face and edge of a frame (the background of axes, of a legend and of a text box),
      of an arrow and of a scale bar;
    - kept: images and colour meshes (maps, heatmaps, the strip of a colour bar), the faces of scatter dots, of
      marker symbols, of bars and of colour chips, every saturated colour, and what is drawn on top of a map;
    - on top of a map: a piece of an axes or of the figure (a text, a line, a legend, a scale bar, an outline)
      whose drawn box has its centre on an image or a colour mesh. The drawn box is cut to the axes when the
      piece is clipped to them, so an outline that runs off the map counts by the part that shows. The frame of
      the axes that hold the map (spines, ticks, tick labels, titles) is on the page; inset axes that lie wholly
      on a map are on the map, but for the tick labels and titles of theirs that stick out of it;
    - a text on a bar: a text whose centre lies on a filled patch that keeps its face (a bar, a band of a flow
      chart; not a faint band, less than FACE_ALPHA opaque) keeps its colour too, as it was chosen to read on
      that face. So does a text in a box of its own with a saturated face, and the text of a filled table cell;
    - markers with no face (x, +) are all edge, so their colour is swapped; a filled dot keeps its face, so a
      black dot is seen on a dark page only by its rim.

    A block inside another for the same figure does nothing more (the colours are swapped once)."""
    name = page()
    bg = PAGE_COLORS[name]
    if name != "dark" or getattr(fig, _PAGED, False):
        yield bg
        return
    swap = _swap_neutral(fig)
    setattr(fig, _PAGED, True)
    try:
        yield bg
    finally:
        swap.restore()
        try:
            delattr(fig, _PAGED)
        except AttributeError:
            pass
        fig.stale = True


_GENE_TOKEN = re.compile(r"[A-Z][A-Z0-9\-/]*[0-9A-Z]\+?")   # a gene symbol ('CD8A', 'HLA-DRA', 'PDGFRB+')


def shorten_genes(name, n_genes):
    """Keep the first `n_genes` genes of each comma-separated gene list inside parentheses of a label name, with
    no ellipsis: 'Podocyte (NPHS1, NPHS2, PODXL)' -> 'Podocyte (NPHS1, NPHS2)' for n_genes 2. A parenthesis whose
    items are not all gene symbols ('(P2)', '(early, late)') is kept as it is; ';' separates lists inside one
    parenthesis. n_genes None or < 1: the name unchanged."""
    if name is None or not n_genes or int(n_genes) < 1:
        return name
    n = int(n_genes)

    def seg(x):
        items = [t.strip() for t in x.split(",")]
        if len(items) > n and all(_GENE_TOKEN.fullmatch(t) for t in items):
            return ", ".join(items[:n])
        return x.strip()

    def rep(m):
        return "(" + "; ".join(seg(x) for x in m.group(1).split(";")) + ")"
    return re.sub(r"\(([^()]*)\)", rep, str(name))


def members_text(members, max_members=None):
    """'10, 37' from a member list (K ints or strings, or a 'K,K' string); with max_members, the first
    max_members then '+n' for the rest ('10, 37, +3')."""
    if members is None:
        return ""
    if isinstance(members, str):
        members = [m.strip() for m in members.split(",") if m.strip()]
    vals = []
    for m in members:
        if m is None or (isinstance(m, float) and np.isnan(m)):
            continue
        vals.append(str(int(m)) if isinstance(m, (int, np.integer, float)) and float(m).is_integer() else str(m))
    if max_members is not None and int(max_members) >= 0 and len(vals) > int(max_members):
        rest = len(vals) - int(max_members)
        vals = vals[:int(max_members)] + [f"+{rest}"]
    return ", ".join(vals)


def label_text(k, name=None, mode="K:name", members=None, max_members=None, name_genes=None):
    """Display label of label K: 'K', 'name', 'K:name' (name == str(K) collapses to 'K'), or with members
    'members:name' -> '10, 37 Macrophage' and 'name (members)' -> 'Macrophage (10, 37)'. members: the labels a
    group holds (a list or 'K,K'); None means the label stands for itself (members = [K]); an empty list (a
    background group) shows the name alone. max_members caps the list ('+n' for the rest); name_genes shortens
    gene lists in parentheses of the name to their first N genes (shorten_genes)."""
    k = str(int(k)) if isinstance(k, (int, np.integer, float)) and float(k).is_integer() else str(k)
    name = None if name is None or (isinstance(name, float) and np.isnan(name)) else str(name)
    if name is not None and name_genes:
        name = shorten_genes(name, name_genes)
    if mode in MEMBER_MODES:
        mem = members_text([k] if members is None else members, max_members)
        if not name:
            return mem or k
        if not mem:
            return name
        return f"{mem} {name}" if mode == "members:name" else f"{name} ({mem})"
    if mode == "K" or not name or name == k:
        return k
    if mode == "name":
        return name
    return f"{k}:{name}"


def size_handles(values, to_size, fmt="{:g}", face=MUTED, edge="none", lw=0.0):
    """Legend handles of dot sizes (for size_legend or a place_legends spec's `handles`): `to_size(v)` gives
    the scatter `s` (points^2)."""
    return [Line2D([], [], ls="", marker="o", markersize=np.sqrt(float(to_size(v))), markerfacecolor=face,
                   markeredgecolor=edge, markeredgewidth=lw, label=fmt.format(v)) for v in values]


# ---------------------------------------------------------------- dot matrix

SIZE_SCALES = ("sqrt", "linear")
DOT_SIZE_SCALES = SIZE_SCALES + ("log1p",)    # log1p: `plot crosstab --size-scale log1p`


def dot_area_fraction(f, scale="sqrt", s0=0.01):
    """Dot area as a fraction of the largest dot, for a size f in [0, 1] (f = 1 fills the cell): 'sqrt' (area ~
    sqrt f), 'linear' (area ~ f) or 'log1p' (area ~ log(1 + f / s0), s0 a share, e.g. 0.01 for 1%: a log scale,
    so a big share is drawn much less than proportionally larger than a small one)."""
    f = np.asarray(f, dtype=float)
    if scale == "sqrt":
        return np.sqrt(f)
    if scale == "linear":
        return f
    if scale == "log1p":
        if not s0 > 0:
            raise ValueError(f"dot size scale log1p needs s0 above 0, got {s0!r}")
        return np.log1p(f / s0) / np.log1p(1.0 / s0)
    raise ValueError(f"unknown dot size scale {scale!r} ({', '.join(DOT_SIZE_SCALES)})")


def dot_matrix(ax, color, size, vmax=None, smax=1.0, cell_mm=3.0, cmap_name=DIV_CMAP, grid=True, vmin=None,
               edge=INK, edge_lw=0.2, scale="sqrt", s0=0.01):
    """Dot plot of two rows x cols matrices on `ax` (row i at y = i + 0.5, top to bottom): dot colour =
    `color` (log2 enrichment; diverging map centred at 0, +-vmax, default the 98th percentile of |color|
    and at least 1; values beyond take the end colours; vmin: a sequential range vmin..vmax instead). Dot
    area grows with `size` / smax (share in [0, 1] by default; a dot of `smax` fills a `cell_mm` cell):
    scale "sqrt" (default, the manuscript convention: area ~ sqrt(share), so small shares stay visible),
    "linear" (area ~ share) or "log1p" (area ~ log(1 + share / s0), see dot_area_fraction). NaN cells are left
    empty. Returns (scatter, to_s, vmax): to_s maps a size value to the scatter `s` (points^2), for
    `size_legend` / `size_handles`."""
    if scale not in DOT_SIZE_SCALES:
        raise ValueError(f"unknown dot size scale {scale!r} ({', '.join(DOT_SIZE_SCALES)})")
    if scale == "log1p":
        dot_area_fraction(0.0, scale, s0)        # checks s0
    c, s = np.asarray(color, dtype=float), np.asarray(size, dtype=float)
    nr, nc = c.shape
    finite = c[np.isfinite(c)]
    vmax = vmax or (max(1.0, float(np.percentile(np.abs(finite), 98))) if finite.size else 1.0)
    vmin = -vmax if vmin is None else vmin
    dmax = (cell_mm * 0.95 / 25.4 * 72) ** 2   # points^2 of a dot filling a cell

    def to_s(v):
        f = np.clip(np.nan_to_num(v) / smax, 0, 1)
        if scale == "log1p":
            return dmax * dot_area_fraction(f, scale, s0)
        return dmax * (np.sqrt(f) if scale == "sqrt" else f)

    yy, xx = np.mgrid[0:nr, 0:nc]
    ok = np.isfinite(c) & np.isfinite(s)
    sc = ax.scatter(xx[ok] + 0.5, yy[ok] + 0.5, s=to_s(s[ok]), c=np.clip(c[ok], vmin, vmax), cmap=cmap(cmap_name),
                    vmin=vmin, vmax=vmax, edgecolors=edge, linewidths=edge_lw)
    ax.set_xlim(0, nc)
    ax.set_ylim(nr, 0)
    if grid:
        for i in range(nr):
            ax.axhline(i + 0.5, color="#eeeeee", lw=0.3, zorder=0)
    return sc, to_s, vmax


# ---------------------------------------------------------------- layout in mm (moved from cartoagent/plotting.py)

def add_axes_mm(fig, x, y, w, h, **kw):
    """Axes at (x, y) mm from the figure's lower-left corner, size w x h mm."""
    W, H = (v / MM for v in fig.get_size_inches())
    return fig.add_axes([x / W, y / H, w / W, h / H], **kw)


def renderer(fig):
    """The figure's renderer after a draw (to measure text)."""
    fig.canvas.draw()
    return fig.canvas.get_renderer()


def swatch_edge(c):
    """A thin grey edge for near-white swatches (e.g. #FFFFFF), which vanish on a white background; else 'none'."""
    try:
        r, g, b = matplotlib.colors.to_rgb(c)
    except ValueError:
        return "none"
    return "#999999" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.92 else "none"
