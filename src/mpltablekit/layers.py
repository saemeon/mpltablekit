"""Layers: plain matplotlib artists placed on a selection of table cells.

Each layer puts one matplotlib artist on ``Selection.transform``, so it follows the
cells. Function forms (`shade`, `outline`, `rule`, `heat`, ...) configure the
six base layers.
"""

from __future__ import annotations

import math
import os
import weakref
from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Literal, NamedTuple, cast, overload

import numpy as np
import pandas as pd
from matplotlib import colormaps, rcParams
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Colormap, Normalize, to_rgba
from matplotlib.font_manager import FontProperties
from matplotlib.image import AxesImage, imread
from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnnotationBbox, OffsetBox, PackerBase, TextArea
from matplotlib.patches import (
    ConnectionPatch,
    Ellipse,
    FancyBboxPatch,
    Patch,
    PathPatch,
    Rectangle,
)
from matplotlib.path import Path
from matplotlib.text import Text
from matplotlib.textpath import text_to_path
from matplotlib.transforms import (
    Bbox,
    BboxBase,
    BboxTransformTo,
    IdentityTransform,
    ScaledTranslation,
    Transform,
    TransformedBbox,
)

from ._backend import FILL_ZORDER, OUTLINE_ZORDER, SPAN_ZORDER

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from numpy.typing import ArrayLike

    from ._table import Table
    from .grid import Selection

__all__ = [
    "AxesLayer",
    "CellContent",
    "ImageLayer",
    "Layer",
    "LayerGroup",
    "LinkLayer",
    "PatchLayer",
    "PathLayer",
    "TextLayer",
    "add_content",
    "add_note",
    "apply",
    "outline",
    "annotate",
    "heat",
    "map_cells",
    "refuse_per",
    "rule",
    "selection_transform",
    "shade",
    "span",
]

Pad = float | tuple[float, float]


class _FittedBbox(BboxBase):
    """A live display bbox grown by a pad in points, optionally made square.

    With a `ratio` (width over height), the padded box shrinks to the largest
    centred box of that ratio inside it.
    """

    def __init__(
        self,
        bbox: BboxBase,
        pad: Pad,
        figure: Figure,
        square: bool,
        ratio: float | None = None,
    ):
        super().__init__()
        self._bbox = bbox
        self._pad = np.broadcast_to(np.asarray(pad, dtype=float), (2,))
        self._dpi = figure.dpi_scale_trans
        self._square = square
        self._ratio = ratio
        # a change of the cells or of the dpi invalidates every transform built on it
        self.set_children(bbox, self._dpi)

    def get_points(self) -> np.ndarray:
        # clear the flag, or a later change of a child does not reach the parents
        if self._invalid:
            self._points = self._fit()
            self._invalid = 0
        return self._points

    def _fit(self) -> np.ndarray:
        (x0, y0), (x1, y1) = self._bbox.get_points()
        if self._square:
            side = max(x1 - x0, y1 - y0)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            x0, x1, y0, y1 = cx - side / 2, cx + side / 2, cy - side / 2, cy + side / 2
        px, py = self._pad * self._dpi.get_matrix()[0, 0] / 72
        x0, y0, x1, y1 = x0 - px, y0 - py, x1 + px, y1 + py
        if self._ratio is not None:
            w, h = x1 - x0, y1 - y0
            w, h = min(w, h * self._ratio), min(h, w / self._ratio)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        points = np.array([[x0, y0], [x1, y1]])
        return points


#: loc of `Selection.inset` -> the place in the box, from 0 (left, lower) to 1
_INSET_LOCS = {
    f"{v} {h}".strip(): (x, y)
    for v, y in (("lower", 0.0), ("center", 0.5), ("upper", 1.0))
    for h, x in (("left", 0.0), ("center", 0.5), ("right", 1.0))
} | {"left": (0.0, 0.5), "center": (0.5, 0.5), "right": (1.0, 0.5)}


class _InsetBbox(BboxBase):
    """A live part of a display bbox: a size in points at a place in it."""

    def __init__(self, bbox: BboxBase, inset: Inset, figure: Figure) -> None:
        super().__init__()
        self._bbox = bbox
        self._size = inset.width, inset.height
        self._place = _INSET_LOCS[inset.loc]
        self._pad = np.broadcast_to(np.asarray(inset.pad, dtype=float), (2,))
        self._dpi = figure.dpi_scale_trans
        self.set_children(bbox, self._dpi)

    def get_points(self) -> np.ndarray:
        # clear the flag, or a later change of a child does not reach the parents
        if self._invalid:
            pt = self._dpi.get_matrix()[0, 0] / 72
            low, high = self._bbox.get_points()
            low, high = low + self._pad * pt, high - self._pad * pt
            size = np.array(
                [
                    full if given is None else given * pt
                    for given, full in zip(self._size, high - low, strict=True)
                ]
            )
            start = low + (high - low - size) * self._place
            self._points = np.array([start, start + size])
            self._invalid = 0
        return self._points


class Inset(NamedTuple):
    """The part of its cells a selection of `Selection.inset` stands for."""

    width: float | None
    height: float | None
    loc: str
    pad: Pad

    def transform(self, whole: Transform, figure: Figure) -> Transform:
        """Return the transform of the part, from the transform of the cells."""
        display = TransformedBbox(Bbox.unit(), whole)
        return BboxTransformTo(_InsetBbox(display, self, figure))


def selection_transform(
    selection: Selection, pad: Pad = 0, *, square: bool | Literal["inside"] = False
) -> Transform:
    """Return the selection's transform, grown by a pad in points.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    pad : float or (float, float)
        Space added on each side of the cells, in points; a pair gives the
        horizontal and the vertical pad. Negative values shrink.
    square : bool or "inside"
        If True, the box is the square around the cells (side: the longer side),
        so a unit circle on it is a circle on screen. If "inside", it is the
        largest square in the middle of the padded box (side: the shorter side).

    Returns
    -------
    matplotlib.transforms.Transform
        Transform from selection coordinates ((0, 0) bottom left, (1, 1) top right
        of the padded box) to display coordinates.
    """
    if square not in (True, False, "inside"):
        raise ValueError(f"square {square!r}: use True, False or 'inside'")
    if not square and np.all(np.asarray(pad) == 0):
        return selection.transform
    display = TransformedBbox(Bbox.unit(), selection.transform)
    inside = square == "inside"
    fitted = _FittedBbox(
        display,
        pad,
        selection.get_figure(),
        bool(square) and not inside,
        ratio=1.0 if inside else None,
    )
    return BboxTransformTo(fitted)


def _place(artist: Artist, ax: Axes, props: dict[str, Any]) -> Artist:
    # elements often sit outside the axes (notes, shapes around the table)
    props.setdefault("clip_on", False)
    artist.set(**props)
    ax.add_artist(artist)
    return artist


class Layer:
    """Artists placed on a selection of table cells.

    The base of every layer, and the layer a verb makes for artists it makes
    itself. An artist that is in no figure yet is added to the axes of the
    table, unclipped (``clip_on=False``), as layers often sit outside the axes;
    set its properties after, e.g. ``layer.set(clip_on=True)``. A layer on a
    drawn table joins the table's layers (``Table.layers``), so `remove` and
    ``Table.artists`` work.

    A layer whose artists do not follow the cells by their transform (e.g.
    artists in display coordinates) places them again in `update_positions`,
    which the table calls after each layout.

    A layer in the layout (`set_in_layout`) is a content layer: the table makes
    room for it, as for a cell text. A subclass says how much room by
    `get_required_width` and `get_required_height`; this base class needs none.

    Parameters
    ----------
    selection : Selection
        Cells the layer is placed on.
    artists : sequence of matplotlib.artist.Artist
        Artists of the layer, e.g. placed on ``selection.transform``.
    label : str or None
        Name of the layer, e.g. the verb that made it; see `set_label`.

    Attributes
    ----------
    selection : Selection
        Cells the layer is placed on.
    artists : list of matplotlib.artist.Artist
        Artists of the layer, added to the figure.
    parent : LayerGroup or None
        Group that holds the layer: another group, the table's layers, or None
        for a layer removed or on no drawn table.

    Examples
    --------
    >>> line = Line2D([0, 1], [0, 1], transform=sel.transform)
    >>> layer = mtk.Layer(sel, [line], label="diagonal")
    """

    parent: LayerGroup | None
    _in_layout: bool = False
    # a layer styles its table, so no row is inserted after it; a text of the
    # frame lies outside the grid and does not
    _styles_table: bool = True

    def __init__(
        self,
        selection: Selection,
        artists: Sequence[Artist],
        *,
        label: str | None = None,
    ) -> None:
        if selection.table is not None:
            what = f"a layer ({type(self).__name__})" if self._styles_table else None
            selection.table._use(selection, what)
        self.selection = selection
        self.artists = list(artists)
        self.parent = None
        self.set_label(label)
        for artist in self.artists:
            if artist.get_figure(root=False) is None:
                _place(artist, selection.get_axes(), {})
        if selection.table is not None:
            selection.table.layers._adopt(self)

    @property
    def artist(self) -> Artist:
        """The first artist of the layer."""
        return self.artists[0]

    @property
    def label(self) -> str:
        """Name of the layer; see `set_label`."""
        return self._label

    def get_label(self) -> str:
        """Return the name of the layer, as ``Artist.get_label``."""
        return self._label

    def set_label(self, label: str | None) -> None:
        """Set the name of the layer.

        A verb names its layer after itself (``"shade"``), and the parts of a
        layer after their role (``"bars"``, ``"zero_lines"``); a group selects
        layers by name, e.g. ``t.layers["shade"]``. This is not the label of the
        artists, which ``set(label=...)`` sets for a legend.

        Parameters
        ----------
        label : str or None
            Name; None for no name (``""``).
        """
        self._label = "" if label is None else str(label)

    def set(self, **props: Any) -> None:
        """Set properties on every artist of the layer, as ``Artist.set``."""
        for artist in self.artists:
            artist.set(**props)

    def update_positions(self) -> None:
        """Place the artists again after the table's layout.

        The table calls it on each of its layers after each layout (each draw,
        resize or tight layout). It does nothing here; a layer whose artists do
        not follow ``selection.transform`` overrides it.
        """

    def get_in_layout(self) -> bool:
        """Return whether the table makes room for the layer; see `set_in_layout`."""
        return self._in_layout

    def set_in_layout(self, in_layout: bool) -> None:
        """Set whether the table makes room for the layer, as for a cell text.

        A layer in the layout is a content layer. At each layout the table asks
        it for `get_required_width` if its selection lies in one column, and
        for `get_required_height` if it lies in one row; a column and a row are
        at least as wide and high as their texts and content layers need. The
        content replaces the cell text: the texts of the layer's cells are
        hidden (they stay readable, e.g. by ``Selection.texts``), and
        ``Selection.set(text=...)`` on these cells raises. The artists move to
        `CONTENT_ZORDER`, under a `span`; set a ``zorder`` after this call to
        place them elsewhere. Out of the layout, the cell texts show again and
        the artists go back to their z-order. `remove` takes the layer out of
        the layout.

        Parameters
        ----------
        in_layout : bool
            If True, the layer is in the layout.

        Raises
        ------
        NotImplementedError
            If the table places its own cells (a wrapped plottable table).
        """
        in_layout = bool(in_layout)
        if in_layout == self._in_layout:
            return
        self.selection.get_table()._set_content(self, in_layout)
        self._in_layout = in_layout

    def get_required_width(self, renderer) -> float:
        """Return the width the layer needs in the layout, in display units.

        The table asks a layer in the layout (`set_in_layout`) whose selection
        lies in one column, before it places the cells. The width is that of
        the cell, padding included, and depends only on the layer's own content
        and the dpi, never on where the cells are. This base class needs none
        (0); a subclass overrides it.

        Parameters
        ----------
        renderer : matplotlib.backend_bases.RendererBase
            Renderer to measure with.
        """
        return 0.0

    def get_required_height(self, renderer, width: float) -> float:
        """Return the height the layer needs for a given width, in display units.

        The table asks a layer in the layout (`set_in_layout`) whose selection
        lies in one row, after the column widths are set, so a height may
        depend on the width (an image that keeps its aspect). The height is
        that of the row, padding included. This base class needs none (0); a
        subclass overrides it.

        Parameters
        ----------
        renderer : matplotlib.backend_bases.RendererBase
            Renderer to measure with.
        width : float
            Width of the layer's cells, in display units.
        """
        return 0.0

    def _mtk_font_extent(self, renderer) -> tuple[float, float] | None:
        """Return the cell width and content height at the cell font size.

        In display units, for the auto font size, which shrinks the cell font
        until the content fits; None for a layer whose size does not follow the
        cell font size.
        """
        return None

    def remove(self) -> None:
        """Remove the artists of the layer from the figure and from its group.

        A layer in the layout leaves it first, so the cell texts show again.
        """
        if self._in_layout:
            self.set_in_layout(False)
        for artist in self.artists:
            artist.remove()
        self.artists = []
        if self.parent is not None:
            self.parent._release(self)


class PatchLayer(Layer):
    """A patch fitted to the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    patch : matplotlib.patches.Patch or None
        Patch in selection coordinates ((0, 0) bottom left, (1, 1) top right). If
        None, a rectangle over the whole box.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    square : bool or "inside"
        If True, the box is the square around the cells; if "inside", the largest
        square in the padded cells, as in `selection_transform`.
    **props
        Patch properties, as ``Patch.set``. Without a ``zorder`` a filled patch
        sits above the cell fills and below the cell edges and texts; a patch
        without fill (``fill=False`` or a transparent ``facecolor``) sits above
        the cell edges, so its edge shows over a cell border.
    """

    def __init__(
        self,
        selection: Selection,
        patch: Patch | None = None,
        *,
        pad: Pad = 0,
        square: bool | Literal["inside"] = False,
        **props: Any,
    ) -> None:
        if patch is None:
            patch = Rectangle((0, 0), 1, 1)
        props["transform"] = selection_transform(selection, pad, square=square)
        _place(patch, selection.get_axes(), props)
        # a patch without fill has a transparent face colour
        if "zorder" not in props and to_rgba(patch.get_facecolor())[3] == 0:
            patch.set_zorder(OUTLINE_ZORDER)
        super().__init__(selection, [patch])


class PathLayer(Layer):
    """A line through points of the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    xy : sequence of (float, float)
        Points of the line in selection coordinates.
    pad : float or (float, float)
        Space added on each side of the cells, in points; negative values trim.
    **props
        Line properties, as ``Line2D.set``. Without a ``zorder`` the line sits
        above the cell fills and below the cell texts.
    """

    def __init__(
        self,
        selection: Selection,
        xy: Sequence[tuple[float, float]],
        *,
        pad: Pad = 0,
        **props: Any,
    ) -> None:
        xs, ys = np.asarray(xy, dtype=float).T
        line = Line2D(xs, ys)
        props["transform"] = selection_transform(selection, pad)
        _place(line, selection.get_axes(), props)
        super().__init__(selection, [line])


class TextLayer(Layer):
    """A text at a point of the box of a selection.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    text : str
        Text to draw.
    xy : (float, float)
        Anchor point in selection coordinates.
    offset : (float, float)
        Shift from the anchor point, in points.
    in_layout : bool
        If True, the layer is a content layer (`Layer.set_in_layout`): it
        replaces the cell text, and its row and column make room for it as for
        a cell text of the same string and font.
    **props
        Text properties, as ``Text.set``. Alignment is centred unless given.

    Examples
    --------
    >>> mtk.TextLayer(t.loc["Oslo", "Note"], "Fjord\\nview", in_layout=True)
    """

    _text_class: type[Text] = Text

    def __init__(
        self,
        selection: Selection,
        text: str,
        xy: tuple[float, float] = (0.5, 0.5),
        *,
        offset: tuple[float, float] = (0, 0),
        in_layout: bool = False,
        **props: Any,
    ) -> None:
        dx, dy = offset
        shift = ScaledTranslation(
            dx / 72, dy / 72, selection.get_figure().dpi_scale_trans
        )
        props.setdefault("ha", "center")
        props.setdefault("va", "center")
        props["transform"] = selection.transform + shift
        artist = self._text_class(xy[0], xy[1], text)
        _place(artist, selection.get_axes(), props)
        super().__init__(selection, [artist])
        self._offset = offset
        _join_layout(self, in_layout, props)

    def get_required_width(self, renderer) -> float:
        """Return the cell width the text needs, in display units.

        The width of the text plus the horizontal `offset`, padded as a cell
        text in the first cell of the selection is padded.
        """
        text = cast(Text, self.artist)
        if not text.get_text():
            return 0.0
        dx = renderer.points_to_pixels(abs(self._offset[0]))
        width = text.get_window_extent(renderer).width + dx
        row, col = self.selection.positions[0]
        return self.selection.get_table()._content_width(row, col, width)

    def get_required_height(self, renderer, width: float) -> float:
        """Return the row height the text needs, in display units.

        As for a cell text: the base row height at the text's font size, plus
        the height of the lines after the first. It does not depend on `width`.
        """
        text = cast(Text, self.artist)
        if not text.get_text():
            return 0.0
        return self.selection.get_table()._content_text_height(text, renderer)


class ImageLayer(Layer):
    """An image on the box of a selection.

    The image is an ``AxesImage`` of the table's axes on ``selection.transform``,
    so it follows the cells. It does not change the axes limits.

    Parameters
    ----------
    selection : Selection
        Cells to place on.
    image : array-like, PIL image, str or path-like
        Image data, as ``AxesImage.set_data`` takes: an array of shape (M, N),
        (M, N, 3) or (M, N, 4), its first row at the top, or a PIL image; or the
        path of an image file, read with ``matplotlib.image.imread``.
    pad : float or (float, float)
        Space added on each side of the cells, in points; negative values shrink.
    aspect : {"equal", "auto"}
        If "equal", the image keeps its aspect ratio (square pixels): it is the
        largest such image inside the padded box, centred. If "auto", it fills the
        padded box.
    in_layout : bool
        If True, the layer is a content layer (`Layer.set_in_layout`): it
        replaces the cell text, and with ``aspect="equal"`` its column is at
        least as wide as the image at the set row height (the base row height
        times a factor set with ``Selection.set(height=)``). The rows do not
        grow for it. With a ``bbox`` the rows are scaled after, so the image may
        be narrower than its column.
    **props
        Image properties, as ``AxesImage.set``, e.g. ``interpolation``, ``cmap``
        or ``alpha``. Without a ``zorder`` the image sits above the cell fills
        and below the cell edges and texts, in the band of filled patches.

    Raises
    ------
    ValueError
        If `aspect` is not "equal" or "auto".

    Examples
    --------
    >>> flag = np.array([[[1, 0, 0]], [[1, 1, 1]], [[1, 0, 0]]], dtype=float)
    >>> layer = mtk.ImageLayer(t.loc["Austria", "flag"], flag, pad=-2)
    """

    def __init__(
        self,
        selection: Selection,
        image: ArrayLike | str | os.PathLike[str],
        *,
        pad: Pad = 0,
        aspect: Literal["equal", "auto"] = "equal",
        in_layout: bool = False,
        **props: Any,
    ) -> None:
        if aspect not in ("equal", "auto"):
            raise ValueError(f"aspect {aspect!r}: use 'equal' or 'auto'")
        if isinstance(image, (str, os.PathLike)):
            image = imread(os.fspath(image))
        ax = selection.get_axes()
        # the extent through the constructor: set_extent would autoscale the axes
        artist = AxesImage(ax, extent=(0, 1, 0, 1), origin="upper")
        artist.set_data(image)
        rows, cols = artist.get_size()
        ratio = cols / rows if aspect == "equal" else None
        if ratio is None and np.all(np.asarray(pad) == 0):
            transform = selection.transform
        else:
            display = TransformedBbox(Bbox.unit(), selection.transform)
            fitted = _FittedBbox(display, pad, selection.get_figure(), False, ratio)
            transform = BboxTransformTo(fitted)
        artist.set_transform(transform)
        # matplotlib's default zorder 0 for an image lies under the cell fills
        artist.set_zorder(FILL_ZORDER + 0.5)
        artist.set_clip_on(False)
        artist.set(**props)
        ax.add_image(artist)
        super().__init__(selection, [artist], label="image")
        self._ratio = ratio
        self._pad = np.broadcast_to(np.asarray(pad, dtype=float), (2,))
        _join_layout(self, in_layout, props)

    def get_required_width(self, renderer) -> float:
        """Return the cell width the image needs at the set row height.

        In display units: the padded height of the selection's rows (their set
        height, not the drawn one) times the aspect ratio, less the horizontal
        pad. 0 with ``aspect="auto"``, which fills any box.
        """
        if self._ratio is None:
            return 0.0
        table = self.selection.get_table()
        height = table._content_row_height(self.selection.rows, renderer)
        padx, pady = (renderer.points_to_pixels(p) for p in self._pad)
        width = max(height + 2 * pady, 0.0) * self._ratio - 2 * padx
        return max(width, 0.0)


class CellContent(Layer):
    """Content packed with matplotlib's offsetbox, drawn in the cells of a selection.

    `box` is an offsetbox tree: texts (``TextArea``), images (``OffsetImage``)
    and drawings (``DrawingArea``), packed side by side (``HPacker``) or one
    over the other (``VPacker``). It is placed with an ``AnnotationBbox`` on
    ``selection.transform``, so it follows the cells. By default the layer is
    a content layer (`Layer.set_in_layout`): it replaces the cell text, and
    its row and column make room for the box.

    `Selection.add_content` is the same as a method. To build the box from each
    cell's value, as splitting a note in brackets off a label, use
    `Selection.map`.

    The texts follow the cell font size. A size in `box` is read at
    matplotlib's default font size (``rcParams["font.size"]`` when the layer is
    made) and scales with the cell font: with the default 10 pt, a
    ``TextArea`` at the default size draws at the cell font size, one at
    ``size="small"`` (8.33 pt) at 0.833 of it, and a packer's ``pad`` and
    ``sep`` of 3 points are 0.3 of the cell font size. So the content shrinks
    with the auto font size, which also counts its width. Images and drawing
    areas keep their size.

    Parameters
    ----------
    selection : Selection
        Cells to place on. The first cell gives the font size, the alignment
        and the padding.
    box : matplotlib.offsetbox.OffsetBox
        Content to draw, e.g. an ``HPacker`` or a ``VPacker`` of ``TextArea``
        and ``OffsetImage`` boxes. A box is drawn once: give each layer its own.
    xy : (float, float) or None
        Anchor point in selection coordinates, as ``AnnotationBbox``'s ``xy``.
        If None, the box sits where the cell text would: by the text's
        horizontal alignment at the padded left edge, the centre or the padded
        right edge, centred vertically. The alignment is read at each draw.
    box_alignment : (float, float) or None
        Point of the box placed on `xy`, as ``AnnotationBbox``'s
        ``box_alignment``: (0, 0) bottom left, (1, 1) top right. If None, the
        centre. Used only with `xy`.
    fontsize : float or None
        Font size, in points, of a text in `box` at matplotlib's default size;
        other sizes scale with it. If None, the font size of the first cell,
        which follows the auto font size.
    in_layout : bool
        If True, the layer is a content layer (`Layer.set_in_layout`): it
        replaces the cell text, and its column is at least as wide as the box
        plus the cell padding, its row at least as high as the box plus the
        space a cell text of one line has above and below.
    **props
        Artist properties of the ``AnnotationBbox``, e.g. ``alpha`` or
        ``zorder``.

    Raises
    ------
    NotImplementedError
        With `in_layout` True, if the table places its own cells (a wrapped
        plottable table).

    Notes
    -----
    An offsetbox draws slower than a cell text: on a table of 1000 cells, each
    with two texts in a ``VPacker``, a draw takes about 1.8 times as long as
    with plain cell texts. The layer measures its box again only when the
    strings or fonts of its texts change; after a change to an image's zoom,
    give a new box.

    Examples
    --------
    >>> from matplotlib.offsetbox import TextArea, VPacker
    >>> box = VPacker(
    ...     children=[TextArea("12.3"), TextArea("+0.4", textprops={"color": "0.5"})],
    ...     align="right",
    ... )
    >>> mtk.CellContent(t.loc["Oslo", "Sales"], box)
    """

    def __init__(
        self,
        selection: Selection,
        box: OffsetBox,
        *,
        xy: tuple[float, float] | None = None,
        box_alignment: tuple[float, float] | None = None,
        fontsize: float | None = None,
        in_layout: bool = True,
        **props: Any,
    ) -> None:
        self.box = box
        self._xy = xy
        self._box_alignment = box_alignment
        self._fontsize = fontsize
        # sizes as given, read against the default font size of now
        self._default_size = float(rcParams["font.size"])
        # the text artist of each TextArea, and its size as given
        self._texts = [
            (text, float(text.get_fontsize()))
            for area in _walk(box)
            if isinstance(area, TextArea)
            for text in [cast(Text, area.get_children()[0])]
        ]
        self._packers = [
            (packer, float(packer.pad or 0.0), float(packer.sep or 0.0))
            for packer in _walk(box)
            if isinstance(packer, PackerBase)
        ]
        self._scale = 0.0
        self._bbox_cache: tuple[Any, Bbox] | None = None
        artist = _CellBox(
            box,
            (0.5, 0.5) if xy is None else xy,
            xybox=(0.0, 0.0),
            xycoords=selection.transform,
            boxcoords="offset points",
            box_alignment=(0.5, 0.5) if box_alignment is None else box_alignment,
            frameon=False,
            pad=0,
            annotation_clip=False,
        )
        artist._mtk_layer = self
        _place(artist, selection.get_axes(), props)
        super().__init__(selection, [artist], label="cell_content")
        self._follow_font()
        _join_layout(self, in_layout, props)

    def _cell_text(self) -> Text:
        row, col = self.selection.positions[0]
        return self.selection.get_table()._content_text(row, col)

    def _reference_size(self) -> float:
        """Return the font size a text at the default size takes, in points."""
        if self._fontsize is not None:
            return float(self._fontsize)
        return float(self._cell_text().get_fontsize())

    def _follow_font(self) -> float:
        """Scale the texts and packer spacing of the box to the reference size.

        Return the reference size in points.
        """
        size = self._reference_size()
        scale = size / self._default_size
        if scale != self._scale:
            self._scale = scale
            for text, given in self._texts:
                text.set_fontsize(given * scale)
            for packer, pad, sep in self._packers:
                packer.pad = pad * scale
                packer.sep = sep * scale
            self.artist.stale = True
        return size

    def _box_bbox(self, renderer) -> Bbox:
        """Return the box's extent, measured again only when its texts change.

        The layout asks several times per draw; the key holds what sizes the
        box: the dpi, the strings and fonts of its texts, and the packer
        spacing.
        """
        key = (
            renderer.points_to_pixels(1.0),
            tuple(
                (text.get_text(), hash(text.get_fontproperties()))
                for text, _ in self._texts
            ),
            tuple((packer.pad, packer.sep) for packer, _, _ in self._packers),
        )
        if self._bbox_cache is None or self._bbox_cache[0] != key:
            self._bbox_cache = (key, self.box.get_bbox(renderer))
        return self._bbox_cache[1]

    def _line_slack(self, renderer, size: float) -> float:
        """Return the space a cell text of one line has above and below it.

        In display units: the base row height at `size` less the height of a
        ``TextArea`` of one line at that size, in the cell text's font.
        """
        font = self._cell_text().get_fontproperties().copy()
        font.set_size(size)
        key = (hash(font), renderer.points_to_pixels(1.0))
        if key not in _LINE_SLACK:
            _LINE_SLACK[key] = self._measure_slack(renderer, font)
        return _LINE_SLACK[key]

    def _measure_slack(self, renderer, font: FontProperties) -> float:
        """Measure `_line_slack` for a font of a set size, in display units."""
        line = TextArea("lp", textprops={"fontproperties": font})
        line.set_figure(self.selection.get_figure())
        text = cast(Text, line.get_children()[0])
        row = self.selection.get_table()._content_text_height(text, renderer)
        return max(row - line.get_bbox(renderer).height, 0.0)

    def get_required_width(self, renderer) -> float:
        """Return the cell width the box needs, in display units.

        The width of the box at the reference font size, padded as a cell text
        in the first cell of the selection is padded.
        """
        self._follow_font()
        width = self._box_bbox(renderer).width
        row, col = self.selection.positions[0]
        return self.selection.get_table()._content_width(row, col, width)

    def get_required_height(self, renderer, width: float) -> float:
        """Return the row height the box needs, in display units.

        The height of the box plus the space a cell text of one line at the
        reference font size has above and below it, so a box of one text line
        needs the base row height. It does not depend on `width`.
        """
        size = self._follow_font()
        height = self._box_bbox(renderer).height
        return height + self._line_slack(renderer, size)

    def _mtk_font_extent(self, renderer) -> tuple[float, float] | None:
        if self._fontsize is not None:
            return None
        width = self.get_required_width(renderer)
        return width, self._box_bbox(renderer).height

    def update_positions(self) -> None:
        """Scale the box to the cell font size after the table's layout."""
        self._follow_font()

    def _place_box(self, renderer) -> None:
        """Anchor the box where the cell text would sit, by its alignment."""
        self._follow_font()
        if self._xy is not None:
            return
        artist = cast(AnnotationBbox, self.artist)
        ha = self._cell_text().get_horizontalalignment()
        side = {"left": -1, "center": 0}.get(ha, 1)
        row, col = self.selection.positions[0]
        pad = self.selection.get_table()._content_pad(row, col, renderer)
        half = self._box_bbox(renderer).width / 2
        # the box is centred on its anchor: shift it in by the pad and half its width
        to_pt = 72 / self.selection.get_figure().dpi
        artist.xy = (0.5 + side / 2, 0.5)
        artist.xybox = (-side * (pad + half) * to_pt, 0.0)


#: (font, pixels per point) -> the space a one-line text has in its row
_LINE_SLACK: dict[tuple[int, float], float] = {}


class _CellBox(AnnotationBbox):
    """An ``AnnotationBbox`` that asks its layer where to sit before it draws."""

    _mtk_layer: CellContent | None = None

    def update_positions(self, renderer) -> None:
        if self._mtk_layer is not None:
            self._mtk_layer._place_box(renderer)
        super().update_positions(renderer)


def _walk(box: Artist) -> Iterator[Artist]:
    """Yield an offsetbox and the boxes and artists in it, depth first."""
    yield box
    for child in box.get_children():
        yield from _walk(child)


class AxesLayer(Layer):
    """An axes over the box of a selection.

    The axes is an inset axes of the table's axes, placed with the selection's
    transform, so it follows the cells. It is a plain matplotlib axes; draw into
    ``layer.ax``.

    Parameters
    ----------
    selection : Selection
        Cells to cover.
    pad : float or (float, float)
        Space added on each side of the cells, in points; negative values shrink.
    **kwargs
        Forwarded to ``Axes.inset_axes``. The face is transparent unless a
        ``facecolor`` is given.
    """

    def __init__(self, selection: Selection, *, pad: Pad = 0, **kwargs: Any) -> None:
        transform = selection_transform(selection, pad)
        kwargs.setdefault("facecolor", "none")
        ax = selection.get_axes().inset_axes(
            (0, 0, 1, 1), transform=transform, **kwargs
        )
        super().__init__(selection, [ax])

    @property
    def ax(self) -> Axes:
        """The axes of the layer."""
        # __init__ gives one artist: the inset axes
        return cast("Axes", self.artists[0])


class LinkLayer(Layer):
    """A link from a point of a selection: an annotation or a connector.

    With ``text``, an ``Annotation`` whose arrow points at `xy` (matplotlib's
    ``annotate``). With ``to``, a ``ConnectionPatch`` from `xy` to the point `to`
    in ``to_coords``, which may be another axes or another selection.

    Parameters
    ----------
    selection : Selection
        Cells the link starts from (or points at).
    xy : (float, float)
        Point on the selection, in selection coordinates.
    text : str or None
        Text of an annotation.
    to : (float, float) or None
        End point of a connector.
    to_coords : str, Transform or Artist
        Coordinates of `to`, as ``ConnectionPatch``'s ``coordsB``: e.g.
        ``chart.transData`` or ``other_selection.transform``.
    **kwargs
        Forwarded to ``Annotation`` (``xytext``, ``textcoords``, ``arrowprops``,
        text properties) or to ``ConnectionPatch`` (``arrowstyle``, line
        properties).
    """

    def __init__(
        self,
        selection: Selection,
        xy: tuple[float, float] = (0.5, 0.5),
        *,
        text: str | None = None,
        to: tuple[float, float] | None = None,
        to_coords: Any = "data",
        **kwargs: Any,
    ) -> None:
        if (text is None) == (to is None):
            raise ValueError("give exactly one of text and to")
        ax = selection.get_axes()
        if text is not None:
            kwargs.setdefault("annotation_clip", False)
            artist = ax.annotate(text, xy, xycoords=selection.transform, **kwargs)
        else:
            assert to is not None  # checked above: exactly one of text and to
            artist = ConnectionPatch(
                xyA=xy, coordsA=selection.transform, xyB=to, coordsB=to_coords, **kwargs
            )
            artist.set_clip_on(False)
            selection.get_figure().add_artist(artist)
        super().__init__(selection, [artist])


class LayerGroup(Layer):
    """Layers combined into one, as a list of layers that is itself a layer.

    A group holds its layers: each knows it as its ``parent``, and a group
    taken into another group nests. A group is a sequence of its layers:
    ``len(g)``, ``for layer in g``, ``g[i]`` and ``g[i:j]``. ``g[label]`` gives
    a group of the outermost layers inside it with that label. Its artists are
    those of its layers at the time asked, so a layer removed from a group
    leaves it. `set` and `remove` go to every layer.

    Parameters
    ----------
    selection : Selection
        Cells the group covers.
    layers : sequence of Layer
        Layers to combine; each leaves the group that held it before.
    label : str or None
        Name of the group, e.g. the verb that made it; see `Layer.set_label`.

    Attributes
    ----------
    mappable : matplotlib.cm.ScalarMappable or None
        Colour scale of the group, for ``Figure.colorbar``; set by `heat`, and by
        `data_bars` and `icons` with a colormap or a norm.

    Examples
    --------
    >>> t.loc[:, "a"].data_bars().layers["bars"].set(alpha=0.5)
    >>> fig.colorbar(t.layers["heat"][-1].mappable)
    """

    def __init__(
        self,
        selection: Selection,
        layers: Sequence[Layer],
        *,
        label: str | None = None,
    ) -> None:
        self.selection = selection
        self.parent = None
        self.set_label(label)
        self.mappable: ScalarMappable | None = None
        self._layers: list[Layer] = []
        # a view (a slice or a label lookup) refers to layers it does not hold
        self._view = False
        for layer in layers:
            self._adopt(layer)
        if selection.table is not None:
            selection.table.layers._adopt(self)

    @classmethod
    def _of(cls, selection: Selection, layers: Sequence[Layer]) -> LayerGroup:
        """Return a view: a group of layers that keep their own groups."""
        group = cls.__new__(cls)
        group.selection = selection
        group.parent = None
        group.set_label(None)
        group.mappable = None
        group._layers = list(layers)
        group._view = True
        return group

    @classmethod
    def _root(cls, table: Table) -> LayerGroup:
        """Return the group of a table's layers, which no group holds."""
        group = cls._of(table.cells[:, :], [])
        group._view = False
        return group

    def _adopt(self, layer: Layer) -> None:
        if layer.parent is not None:
            layer.parent._release(layer)
        self._layers.append(layer)
        layer.parent = self

    def _release(self, layer: Layer) -> None:
        self._layers.remove(layer)
        layer.parent = None

    @property
    def layers(self) -> list[Layer]:
        """Layers of the group, in the order added; a new list on each access."""
        return list(self._layers)

    @property
    def artists(self) -> list[Artist]:
        """Artists of the layers of the group, in the order of the layers."""
        return [artist for layer in self._layers for artist in layer.artists]

    @property
    def labels(self) -> list[str]:
        """Labels of the layers inside the group, each once, in order."""
        found: dict[str, None] = {}
        for layer in self._layers:
            if layer.label:
                found[layer.label] = None
            if isinstance(layer, LayerGroup):
                found |= dict.fromkeys(layer.labels)
        return list(found)

    def __len__(self) -> int:
        return len(self._layers)

    def __iter__(self) -> Iterator[Layer]:
        return iter(list(self._layers))

    @overload
    def __getitem__(self, key: int) -> Layer: ...
    @overload
    def __getitem__(self, key: slice | str) -> LayerGroup: ...
    def __getitem__(self, key: int | slice | str) -> Layer | LayerGroup:
        """Return a layer by position, or a group by slice or label."""
        if isinstance(key, str):
            return LayerGroup._of(self.selection, self._find(key))
        if isinstance(key, slice):
            return LayerGroup._of(self.selection, self._layers[key])
        return self._layers[key]

    def _find(self, label: str) -> list[Layer]:
        found: list[Layer] = []
        for layer in self._layers:
            if layer.label == label:
                found.append(layer)
            elif isinstance(layer, LayerGroup):
                found += layer._find(label)
        return found

    def add(self, layer: Layer) -> None:
        """Add a layer to the group; it leaves the group that held it.

        Raises
        ------
        TypeError
            If the group is a view (a slice or a label lookup), which holds no
            layers.
        """
        if self._view:
            raise TypeError("a slice or label lookup of a group holds no layers")
        self._adopt(layer)

    def set(self, **props: Any) -> None:
        """Set properties on every artist of every layer, as ``Artist.set``."""
        for layer in self._layers:
            layer.set(**props)

    def update_positions(self) -> None:
        """Place the artists of every layer again, in the order added."""
        for layer in list(self._layers):
            layer.update_positions()

    def get_in_layout(self) -> bool:
        """Return whether any layer of the group is in the layout."""
        return any(layer.get_in_layout() for layer in self._layers)

    def set_in_layout(self, in_layout: bool) -> None:
        """Set whether the table makes room for each layer of the group.

        See `Layer.set_in_layout`. Each layer asks for its own cells.

        Parameters
        ----------
        in_layout : bool
            If True, every layer of the group is in the layout.
        """
        for layer in self._layers:
            layer.set_in_layout(in_layout)

    def remove(self) -> None:
        """Remove every layer from the figure, and the group from its group."""
        for layer in list(self._layers):
            layer.remove()
        # a view does not hold its layers, so they do not leave it on their own
        self._layers = []
        if self.parent is not None:
            self.parent._release(self)


def _join_layout(layer: Layer, in_layout: bool, props: dict[str, Any]) -> None:
    """Put a new layer in the layout; a ``zorder`` given in `props` still wins."""
    if not in_layout:
        return
    try:
        layer.set_in_layout(True)
    except NotImplementedError:
        # a layer the table cannot make room for is not left half made
        layer.remove()
        raise
    if "zorder" in props:
        layer.set(zorder=props["zorder"])


def map_cells(
    layer: Callable[..., Layer],
    selection: Selection,
    *args: Any,
    na_action: Literal["ignore"] | None = None,
    **params: Any,
) -> Selection:
    """Make one layer per cell, with parameters from the cell's value.

    Natural mode: per cell; one layer on each cell, no ``per=``. If the
    selection holds a body cell, only its body cells get a layer, as in
    `Selection.set`.

    Parameters
    ----------
    layer : callable
        Base layer class or any callable ``layer(cell_selection, *args, **params)``.
    selection : Selection
        Cells to map over.
    *args
        Positional arguments of `layer`; a callable is called with the value.
    na_action : {None, "ignore"}
        If None, make a layer on the cells without a data value too, as
        ``DataFrame.map``: a callable gets NaN or None for a missing value, and
        None for each cell of a selection without body cells. If "ignore", skip
        these cells.
    **params
        Keyword arguments of `layer`; a callable is called with the value, e.g.
        ``facecolor=lambda v: "red" if v < 0 else "none"``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["map_cells"]`` holds a
        `LayerGroup` of one layer per mapped cell.
    """
    if na_action not in ("ignore", None):
        raise ValueError(f"na_action {na_action!r}: use 'ignore' or None")
    layers = []
    cells = selection
    # as `set`: with a body cell in the selection, only the body cells count
    body = [
        position
        for position, key in zip(selection.positions, selection.keys(), strict=True)
        if key is not None
    ]
    if body:
        cells = replace(selection, positions=tuple(body))
    for cell, value in _valued_cells(cells, _data_values(cells), na_action):
        cell_args = [_resolve(a, value) for a in args]
        cell_params = {k: _resolve(v, value) for k, v in params.items()}
        made = layer(cell, *cell_args, **cell_params)
        # a verb as `layer` returns its selection; its layer is the last one made
        layers.append(made if isinstance(made, Layer) else _last_layer(cell))
    LayerGroup(selection, layers, label="map_cells")
    return selection


def _map(
    selection: Selection,
    func: Callable[[Any], Any],
    na_action: str | None = None,
    pass_cell: bool = False,
) -> Selection:
    """Call `func` for each cell; the body of `Selection.map`."""
    if na_action not in ("ignore", None):
        raise ValueError(f"na_action {na_action!r}: use 'ignore' or None")
    layers = []
    # as `set`: header and label cells give their labels, body cells their data
    for cell, value in _valued_cells(selection, selection.values, na_action):
        result = func(cell if pass_cell else value)
        if isinstance(result, OffsetBox):
            layers.append(CellContent(cell, result))
        elif isinstance(result, dict) or (result is not None and not pass_cell):
            hint = (
                "call cell.set(...) in the function"
                if pass_cell
                else "return a matplotlib.offsetbox box (e.g. TextArea, HPacker, "
                "VPacker) or None, or act on the cell with pass_cell=True"
            )
            msg = (
                f"map: the function returned {type(result).__name__} for cell "
                f"{cell.positions[0]}; {hint}"
            )
            raise TypeError(msg)
    if layers:
        LayerGroup(selection, layers, label="map")
    return selection


_APPLY_AXES = {0: 0, "index": 0, 1: 1, "columns": 1, None: None}


def apply(
    selection: Selection,
    func: Callable[..., Any],
    axis: int | str | None = 0,
    **kwargs: Any,
) -> Selection:
    """Call a function on each column, each row or the whole selection.

    Natural mode: per column or row, by `axis`; no ``per=``.

    The function gets a `Selection`, not a Series as in ``Styler.apply``, so it
    can use every verb on it: each part is of the kind of the whole, as in
    ``DataFrame.groupby(...).apply``. The data is in ``part.values``. For a
    function of each cell, use `Selection.map`.

    Parameters
    ----------
    selection : Selection
        Cells to work on. A column or row holds only its selected cells.
    func : callable
        Function ``func(part, **kwargs)`` that acts on the part with the verbs,
        e.g. a verb itself (``mtk.data_bars``). What it returns is not used.
    axis : {0, "index", 1, "columns", None}
        Parts, as in ``Styler.apply``: each column (0 or "index"), from the
        left; each row (1 or "columns"), from the top; or the whole selection
        at once (None). An empty selection has no part.
    **kwargs
        Keyword arguments of `func`.

    Returns
    -------
    Selection
        `selection`, so verbs chain.

    Raises
    ------
    ValueError
        If `axis` is not one of the values above.
    TypeError
        If `func` returns a dict of properties or an offsetbox, which would be
        lost: call ``part.set(...)`` or ``cell.add_content(box)`` instead.

    Examples
    --------
    Data bars with a scale of their own in each column:

    >>> t.loc[:, ["Sales", "Margin"]].apply(mtk.data_bars, axis=0)

    An outline around each row whose sum is above 10:

    >>> def outline_large(row):
    ...     if sum(row.values) > 10:
    ...         row.outline()
    >>> t.loc[:, :].apply(outline_large, axis=1)
    """
    try:
        direction = _APPLY_AXES[axis]
    except (KeyError, TypeError):
        msg = f"axis {axis!r}: use 0 or 'index', 1 or 'columns', or None"
        raise ValueError(msg) from None
    groups: dict[int, list[tuple[int, int]]] = {}
    for position in selection.positions:
        # axis 0 gives columns: group by the column of the position
        key = 0 if direction is None else position[1 - direction]
        groups.setdefault(key, []).append(position)
    for key in sorted(groups):
        part = replace(selection, positions=tuple(groups[key]))
        result = func(part, **kwargs)
        if isinstance(result, dict | OffsetBox):
            msg = (
                f"apply: the function returned {type(result).__name__}, which is not "
                "used; call part.set(...) or cell.add_content(box) in the function"
            )
            raise TypeError(msg)
    return selection


def add_content(
    selection: Selection,
    box: OffsetBox,
    *,
    xy: tuple[float, float] | None = None,
    box_alignment: tuple[float, float] | None = None,
    fontsize: float | None = None,
    in_layout: bool = True,
    **props: Any,
) -> CellContent:
    """Draw a box of texts, images or drawings in a cell, in place of its text.

    Natural mode: per group; one box on the selection, no ``per=``. A box is
    drawn once, so for one box per cell use `Selection.map`.

    Parameters
    ----------
    selection : Selection
        Cells to place on, most often one cell. The first cell gives the font
        size, the alignment and the padding, so style the cells first.
    box : matplotlib.offsetbox.OffsetBox
        Content to draw, e.g. a ``TextArea``, or an ``HPacker`` or ``VPacker``
        of several boxes.
    xy, box_alignment, fontsize, in_layout
        As in `CellContent`.
    **props
        Artist properties of the ``AnnotationBbox``, e.g. ``alpha`` or
        ``zorder``.

    Returns
    -------
    CellContent
        The layer, labelled ``"add_content"``.

    Examples
    --------
    >>> from matplotlib.offsetbox import TextArea
    >>> t.loc["Oslo", "Sales"].add_content(TextArea("12.3"))
    """
    refuse_per("add_content", props)
    layer = CellContent(
        selection,
        box,
        xy=xy,
        box_alignment=box_alignment,
        fontsize=fontsize,
        in_layout=in_layout,
        **props,
    )
    layer.set_label("add_content")
    return layer


def _valued_cells(
    selection: Selection, values: Sequence[Any], na_action: str | None = "ignore"
) -> Iterator[tuple[Selection, Any]]:
    """Yield each cell with its item of `values`; "ignore" skips missing items."""
    for position, value in zip(selection.positions, values, strict=True):
        if na_action == "ignore" and _is_missing(value):
            continue
        yield replace(selection, positions=(position,)), value


def _data_values(selection: Selection) -> list[Any]:
    """Return the data value of each selected cell; None outside the body."""
    # `values` gives header and label cells their labels; these verbs draw by data
    keys = selection.keys()
    values = [
        None if key is None else value
        for value, key in zip(selection.values, keys, strict=True)
    ]
    return values


def _last_layer(selection: Selection) -> Layer:
    return selection.get_table().layers[-1]


def _resolve(param: Any, value: Any) -> Any:
    return param(value) if callable(param) else param


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


# Configurations of the base layers


def refuse_per(verb: str, props: dict[str, Any]) -> None:
    """Raise if a verb that draws one shape over the selection gets ``per=``.

    Such a verb takes no ``per=``, so its ``**props`` would take it and pass it
    on to matplotlib. Call this first in the verb; a verb with ``per=`` uses
    `Selection.split` instead.

    Parameters
    ----------
    verb : str
        Name of the verb, for the message.
    props : dict
        Keyword arguments of the verb.

    Raises
    ------
    TypeError
        If `props` holds ``per``.

    Examples
    --------
    >>> def my_frame(selection, **props):
    ...     mtk.refuse_per("my_frame", props)
    ...     layer = mtk.PatchLayer(selection, fill=False, **props)
    ...     layer.set_label("my_frame")
    ...     return selection
    """
    if "per" in props:
        msg = (
            f"{verb} draws one shape over the whole selection and takes no per=; "
            f"for one {verb} per cell or block, call it on each part, "
            "e.g. with map_cells"
        )
        raise TypeError(msg)


def shade(
    selection: Selection,
    facecolor: Any = "0.9",
    *,
    per: str = "block",
    pad: Pad = 0,
    **props: Any,
) -> Selection:
    """Fill the box of a selection, above the cell fills and below the texts.

    Natural mode: switchable with ``per=``; one patch per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to shade.
    facecolor : color
        Fill colour.
    per : {"block", "cell", "box"}
        Shapes to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one over the box of the selection, gaps included. Title and
        empty rows and columns do not separate blocks. Blocks are taken in
        reading order: each starts at the first selected cell left over (from the
        top, then from the left), grows to the right along its row, then down
        while each next row covers the same columns. A rectangular selection is
        one block.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    **props
        Patch properties, as ``Patch.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The layer, labelled ``"shade"``, is in
        ``selection.layers``: one `PatchLayer`, or a `LayerGroup` of one
        `PatchLayer` per shape.
    """
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    parts = _parts(selection, per)
    layers = [PatchLayer(p, pad=pad, facecolor=facecolor, **props) for p in parts]
    _label(selection, layers, "shade")
    return selection


def _parts(selection: Selection, per: str) -> list[Selection]:
    """Return the parts to draw one shape on each: the selection if only one."""
    parts = selection.split(per)
    return parts if len(parts) > 1 else [selection]


def _label(selection: Selection, layers: Sequence[Layer], label: str) -> Layer:
    """Label the one layer, or group several layers, under a verb's name."""
    if len(layers) > 1:
        return LayerGroup(selection, layers, label=label)
    layers[0].set_label(label)
    return layers[0]


_EDGE_NAMES = {"closed": "BRTL", "open": "", "horizontal": "BT", "vertical": "RL"}


def span(selection: Selection, text: str | None = None, **props: Any) -> Selection:
    """Draw one cell over the box of a selection, above the table.

    Natural mode: per group; one span over the whole selection, no ``per=``.

    The span covers the texts and inner edges of the cells below it. Its fill,
    text colour and font (family, size, weight, slant) come from the top-left
    cell of the box unless given; it has an edge only if that cell shows all
    four edges. If a label over several cells (a spanning header label, a title
    text) covers that cell, the text and its look come from the label.

    Parameters
    ----------
    selection : Selection
        Cells to span, without gaps.
    text : str or None
        Text of the span. If None, the text shown in the top-left cell.
    **props
        ``facecolor``, ``edgecolor``, ``linewidth`` and ``zorder`` go to the
        rectangle; the rest are text properties, as ``Text.set`` (``ha`` sets the
        position too: left, center or right).

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["span"]`` holds a
        `LayerGroup` of the rectangle (``"box"``) and the text (``"text"``).

    Raises
    ------
    ValueError
        If the selection has gaps.
    TypeError
        On a plottable table, or if ``per`` is given.

    Notes
    -----
    The texts of the covered cells are not drawn, so a PDF or SVG does not hold
    them, unless the fill of the span is transparent. Layers under the span
    (e.g. `icons`) are covered, but stay in the file.
    """
    refuse_per("span", props)
    if len(selection.blocks()) > 1:
        msg = "span needs a box of cells without gaps; select the cells to join"
        raise ValueError(msg)
    table = selection.get_table()
    row, col = min(selection.rows), min(selection.cols)
    corner = table.backend.cell(row, col)
    if not hasattr(corner, "visible_edges"):
        # plottable's cells are no artists: no edges, fill or text to copy
        msg = "span needs a table drawn by mtk.table; on plottable, use shade"
        raise TypeError(msg)
    edges = _EDGE_NAMES.get(corner.visible_edges, corner.visible_edges)
    edgecolor = corner.get_edgecolor() if set(edges) >= set("BRTL") else "none"
    rect_props = {
        "facecolor": props.pop("facecolor", corner.get_facecolor()),
        "edgecolor": props.pop("edgecolor", edgecolor),
        "linewidth": props.pop("linewidth", corner.get_linewidth()),
        # below the rules of a header style, which stay visible
        "zorder": props.pop("zorder", SPAN_ZORDER),
    }
    cell_text = table._shown_text(row, col)
    if text is None:
        text = cell_text.get_text()
    if not {"fontproperties", "font_properties", "font"} & props.keys():
        # first, so that a weight or style in `props` changes it
        props = {"fontproperties": cell_text.get_fontproperties().copy(), **props}
    props.setdefault("fontsize", cell_text.get_fontsize())
    props.setdefault("color", cell_text.get_color())
    props.setdefault("zorder", rect_props["zorder"] + 0.01)
    ha = props.setdefault("ha", "center")
    # matplotlib's cell pads its text by a fraction of the cell width; points here
    x, dx = {"left": (0, 2), "center": (0.5, 0), "right": (1, -2)}[ha]
    rect = PatchLayer(selection, **rect_props)
    rect.set_label("box")
    table._cover(selection, rect.artist)
    label = TextLayer(selection, text, (x, 0.5), offset=(dx, 0), **props)
    label.set_label("text")
    LayerGroup(selection, [rect, label], label="span")
    return selection


_SHAPES = ("box", "round", "ellipse", "circle")
_OUTLINE_PER = ("block", "cell", "box", "region")


def outline(
    selection: Selection,
    kind: str = "box",
    *,
    per: str = "block",
    pad: Pad = 0,
    rounding: float = 4,
    inside: bool = False,
    **props: Any,
) -> Selection:
    """Draw an outline around the box of a selection.

    Natural mode: switchable with ``per=``; one outline per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to outline.
    kind : {"box", "round", "ellipse", "circle"}
        Shape: a rectangle, a rectangle with rounded corners, the ellipse in the
        box, or a circle: around the box (diameter: its longer side), or in it
        with ``inside=True``.
    per : {"block", "cell", "box", "region"}
        Shapes to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one over the box of the selection, gaps included, as in
        `shade`. ``"region"`` draws one outline along the outer border of the
        selected cells, with steps where the border steps, and one around each
        hole; only with ``kind="box"``.
    pad : float or (float, float)
        Space added on each side of the cells, in points.
    rounding : float
        Corner radius of ``"round"``, in points.
    inside : bool
        If True, the circle is the largest one in the padded box (diameter: its
        shorter side), so it stays in a wide cell; only with ``kind="circle"``.
        It is in the middle of the cell: centre the text (``ha="center"``) to
        circle a number.
    **props
        Patch properties, as ``Patch.set``, but ``color`` is the colour of the
        edge only. Not filled unless ``fill=True`` or a ``facecolor`` is given.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The layer, labelled ``"outline"``, is in
        ``selection.layers``: one `PatchLayer`, or a `LayerGroup` of one
        `PatchLayer` per shape.
    """
    if kind not in _SHAPES:
        msg = f"kind {kind!r}: use one of {', '.join(map(repr, _SHAPES))}"
        raise ValueError(msg)
    if per not in _OUTLINE_PER:
        msg = f"per {per!r}: use one of {', '.join(map(repr, _OUTLINE_PER))}"
        raise ValueError(msg)
    if inside and kind != "circle":
        raise ValueError(f"inside=True draws a circle, not kind {kind!r}")
    if per == "region" and kind != "box":
        raise ValueError(f'per="region" draws a box outline, not kind {kind!r}')
    # Patch reads color as the colour of edge and face; an outline has an edge
    if "color" in props:
        color = props.pop("color")
        if not {"edgecolor", "ec"} & props.keys():
            props["edgecolor"] = color
    if not {"facecolor", "fc"} & props.keys():
        props.setdefault("fill", False)
    # "region" draws one shape over the whole selection, as "box"
    parts = [selection] if per == "region" else _parts(selection, per)
    square = ("inside" if inside else True) if kind == "circle" else False
    layers = [_outline(p, kind, per, pad, rounding, square, props) for p in parts]
    _label(selection, layers, "outline")
    return selection


def _outline(
    selection: Selection,
    kind: str,
    per: str,
    pad: Pad,
    rounding: float,
    square: bool | Literal["inside"],
    props: dict,
) -> PatchLayer:
    """Draw one outline of `outline` on a part."""
    props = dict(props)
    if per == "region" and len(selection.blocks()) > 1:
        return _region_outline(selection, pad, props)
    if kind == "round":
        return _round_box(selection, pad, rounding, props)
    patch = Rectangle((0, 0), 1, 1) if kind == "box" else Ellipse((0.5, 0.5), 1, 1)
    layer = PatchLayer(selection, patch, pad=pad, square=square, **props)
    return layer


class _RefitPatchLayer(PatchLayer):
    """A patch in display coordinates, placed again by `refit` after each layout."""

    def __init__(
        self, selection: Selection, patch: Patch, refit: Callable[[], None], **props
    ) -> None:
        self._refit = refit
        super().__init__(selection, patch, **props)
        patch.set_transform(IdentityTransform())

    def update_positions(self) -> None:
        self._refit()


def _round_box(
    selection: Selection, pad: Pad, rounding: float, props: dict
) -> PatchLayer:
    # Rounded corners must stay round on screen, so the patch lives in display
    # coordinates and the layout hook refits it each time the table is placed.
    figure = selection.get_figure()
    box = TransformedBbox(Bbox.unit(), selection_transform(selection, pad))
    patch = FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0")

    def refit() -> None:
        (x0, y0), (x1, y1) = box.get_points()
        radius = rounding * figure.dpi / 72
        patch.set_bounds(x0, y0, x1 - x0, y1 - y0)
        patch.set_boxstyle("round", pad=0, rounding_size=radius)

    refit()
    layer = _RefitPatchLayer(selection, patch, refit, **props)
    return layer


# an edge of the region border: start and end on the grid of cells (x right,
# y up), "x" or "y" for a vertical or horizontal edge, and the cell and its side
# that give the edge's place on screen
_Edge = tuple[tuple[int, int], tuple[int, int], str, tuple[int, int], str]


def _region_loops(selection: Selection) -> list[list[tuple[_Edge, _Edge]]]:
    """Return the border of the selected cells as loops of corners.

    Each loop runs counter-clockwise with the cells on its left; a hole runs the
    other way. A corner is the pair of edges that meet there: the vertical edge
    gives its x, the horizontal edge its y. Where two cells touch only at a
    corner, the border turns to stay with the same cell, so they get two loops.
    """
    rows, cols = selection._grid()
    chosen = set(selection.positions)

    def inside(i: int, j: int) -> bool:
        return (
            0 <= i < len(rows) and 0 <= j < len(cols) and (rows[i], cols[j]) in chosen
        )

    edges: list[_Edge] = []
    for i in range(len(rows)):
        for j in range(len(cols)):
            if not inside(i, j):
                continue
            cell = (rows[i], cols[j])
            if not inside(i + 1, j):
                edges.append(((j, -i - 1), (j + 1, -i - 1), "y", cell, "bottom"))
            if not inside(i, j + 1):
                edges.append(((j + 1, -i - 1), (j + 1, -i), "x", cell, "right"))
            if not inside(i - 1, j):
                edges.append(((j + 1, -i), (j, -i), "y", cell, "top"))
            if not inside(i, j - 1):
                edges.append(((j, -i), (j, -i - 1), "x", cell, "left"))
    starting: dict[tuple[int, int], list[_Edge]] = {}
    for edge in edges:
        starting.setdefault(edge[0], []).append(edge)

    def turn(edge: _Edge, nxt: _Edge) -> int:
        # 0 left, 1 straight on, 2 right: keep the cells on the left
        (ax, ay), (bx, by) = edge[0], edge[1]
        (cx, cy), (dx, dy) = nxt[0], nxt[1]
        cross = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)
        return 0 if cross > 0 else 1 if cross == 0 else 2

    used: set[_Edge] = set()
    loops = []
    for first in edges:
        if first in used:
            continue
        loop = [first]
        used.add(first)
        while True:
            edge = loop[-1]
            nxt = min(starting[edge[1]], key=lambda e: turn(edge, e))
            if nxt is first:
                break
            loop.append(nxt)
            used.add(nxt)
        n = len(loop)
        corners = [
            (loop[k], loop[(k + 1) % n])
            for k in range(n)
            if loop[k][2] != loop[(k + 1) % n][2]
        ]
        loops.append(corners)
    return loops


def _region_outline(selection: Selection, pad: Pad, props: dict) -> PatchLayer:
    # The border has steps, so the patch lives in display coordinates and the
    # layout hook refits it each time the table is placed.
    table = selection.get_table()
    figure = selection.get_figure()
    loops = _region_loops(selection)
    pad_x, pad_y = np.broadcast_to(np.asarray(pad, dtype=float), (2,))
    patch = PathPatch(Path(np.zeros((1, 2))))

    def refit() -> None:
        to_display = table.backend.get_transform()
        boxes: dict[tuple[int, int], Bbox] = {}

        def box(cell: tuple[int, int]) -> Bbox:
            if cell not in boxes:
                boxes[cell] = to_display.transform_bbox(table.backend.bounds(*cell))
            return boxes[cell]

        scale = figure.dpi / 72
        vertices: list[tuple[float, float]] = []
        codes: list[Any] = []
        for corners in loops:
            for k, pair in enumerate(corners):
                vertical, horizontal = pair if pair[0][2] == "x" else pair[::-1]
                bx, by = box(vertical[3]), box(horizontal[3])
                x = (
                    bx.x0 - pad_x * scale
                    if vertical[4] == "left"
                    else bx.x1 + pad_x * scale
                )
                y = (
                    by.y0 - pad_y * scale
                    if horizontal[4] == "bottom"
                    else by.y1 + pad_y * scale
                )
                vertices.append((x, y))
                codes.append(Path.MOVETO if k == 0 else Path.LINETO)
            vertices.append(vertices[-len(corners)])
            codes.append(Path.CLOSEPOLY)
        patch.set_path(Path(vertices, codes))

    refit()
    layer = _RefitPatchLayer(selection, patch, refit, **props)
    return layer


_EDGES = {
    "below": ([(0, 0), (1, 0)], 0),
    "above": ([(0, 1), (1, 1)], 0),
    "left": ([(0, 0), (0, 1)], 1),
    "right": ([(1, 0), (1, 1)], 1),
}


def rule(
    selection: Selection,
    where: str = "below",
    *,
    per: str = "block",
    trim: float = 0,
    **props: Any,
) -> Selection:
    """Draw a line along one edge of the box of a selection.

    Natural mode: switchable with ``per=``; one line per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to rule.
    where : {"below", "above", "left", "right"}
        Edge of the box.
    per : {"block", "cell", "box"}
        Lines to draw: one per rectangular block of adjacent selected cells, one
        per cell, or one along the box of the selection, gaps included, as in
        `shade`.
    trim : float
        Length cut from each end of the line, in points (booktabs' ``cmidrule``).
    **props
        Line properties, as ``Line2D.set``. Without a ``zorder`` the line sits
        above the cell edges, so it shows over a cell border.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The layer, labelled ``"rule"``, is in
        ``selection.layers``: one `PathLayer`, or a `LayerGroup` of one
        `PathLayer` per line.
    """
    if where not in _EDGES:
        msg = f"where {where!r}: use one of {', '.join(map(repr, _EDGES))}"
        raise ValueError(msg)
    xy, axis = _EDGES[where]
    pad = (-trim, 0) if axis == 0 else (0, -trim)
    props.setdefault("color", "black")
    props.setdefault("linewidth", 0.8)
    props.setdefault("zorder", OUTLINE_ZORDER)
    parts = _parts(selection, per)
    layers = [PathLayer(p, xy, pad=pad, **props) for p in parts]
    _label(selection, layers, "rule")
    return selection


def heat(
    selection: Selection,
    cmap: str | Colormap | None = None,
    norm: Normalize | None = None,
    *,
    by: str = "all",
    colorbar: bool | dict[str, Any] = False,
    **props: Any,
) -> Selection:
    """Fill each cell by its value through a colormap.

    Natural mode: per cell; one patch on each cell, no ``per=``.

    Parameters
    ----------
    selection : Selection
        Cells to colour. Cells without a numeric value are left as they are.
    cmap : str or matplotlib.colors.Colormap or None
        Colormap. If None, ``rcParams["image.cmap"]``.
    norm : matplotlib.colors.Normalize or None
        Value scale. Give the same one to `heat`, `data_bars` and `icons`, or to
        several tables, to share a scale; limits that it does not have are set
        from the first selection. If None, from the smallest to the largest value
        of each group.
    by : {"all", "row", "column"}
        Groups that get their own scale; only with ``norm=None``.
    colorbar : bool or dict
        If True, draw a colorbar of the scale beside the table's axes, as
        ``Figure.colorbar(mappable, ax=table_axes)``. A dict draws it too and
        passes its items to ``Figure.colorbar`` (e.g. ``{"label": "%"}`` or
        ``{"cax": cax}``). Only with ``by="all"``.
    **props
        Patch properties of each cell's fill, as ``Patch.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["heat"]`` holds a
        `LayerGroup` of one `PatchLayer` per coloured cell; its ``mappable``
        holds the scale for ``Figure.colorbar`` when ``by="all"``.

    Raises
    ------
    ValueError
        If `colorbar` is given with a `by` other than ``"all"``.
    """
    if by not in ("all", "row", "column"):
        raise ValueError(f"by {by!r}: use 'all', 'row' or 'column'")
    if colorbar is not False and by != "all":
        raise ValueError(f'colorbar needs one scale: by="all", not by={by!r}')
    # None is the default colormap, as get_cmap(None) gives it; the stub refuses None
    cmap = colormaps.get_cmap(rcParams["image.cmap"] if cmap is None else cmap)
    data = pd.Series(_data_values(selection), dtype=object)
    values = pd.to_numeric(data, errors="coerce")
    keys = {
        "all": [0] * len(values),
        "row": [row for row, _ in selection.positions],
        "column": [col for _, col in selection.positions],
    }[by]
    norms: dict[Any, Normalize] = {}
    for key in dict.fromkeys(keys):
        if norm is not None:
            if len(values.dropna()):
                # a norm without limits takes them here, as in matplotlib
                norm.autoscale_None(values.dropna())
            norms[key] = norm
        else:
            group = values[[k == key for k in keys]].dropna()
            norms[key] = Normalize(group.min(), group.max())
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    colors = [
        None if math.isnan(value) else cmap(norms[key](value))
        for value, key in zip(values, keys, strict=True)
    ]
    layers = [
        PatchLayer(cell, facecolor=color, **props)
        for cell, color in _valued_cells(selection, colors)
    ]
    group = LayerGroup(selection, layers, label="heat")
    if by == "all":
        mappable = ScalarMappable(norm=norms.get(0, norm), cmap=cmap)
        group.mappable = mappable
        if colorbar is not False:
            kwargs = {} if colorbar is True else dict(colorbar)
            if "cax" not in kwargs:
                kwargs.setdefault("ax", selection.get_axes())
            selection.get_figure().colorbar(mappable, **kwargs)
    return selection


def add_note(
    table: Table,
    text: str,
    *,
    side: str = "below",
    loc: str = "left",
    pad: float = 4,
    **props: Any,
) -> TextLayer:
    """Write a note below or above the table, as a source line.

    The note is one of the table's frame notes (``Table.frame.notes``);
    ``Table.frame.add_note`` does the same and wraps the note at the table
    width.

    Parameters
    ----------
    table : Table
        Table to note.
    text : str
        Text of the note.
    side : {"below", "above"}
        Side of the table.
    loc : {"left", "center", "right"}
        Alignment with the table's edges.
    pad : float
        Space between the table and the note, in points. Notes on one side of the
        table stack in the order they were added (footnote lists of
        `add_footnote` included): the pad is then the space to the note before.
    **props
        Text properties, as ``Text.set``.

    Returns
    -------
    TextLayer
    """
    if side not in ("below", "above"):
        raise ValueError(f"side {side!r}: use 'below' or 'above'")
    layer = _add_frame_text(table, text, "note", side, loc, pad, False, props)
    layer.set_label("add_note")
    return layer


def _add_frame_text(
    table: Table,
    text: str,
    role: str,
    side: str,
    loc: str,
    pad: float,
    wrap: bool,
    props: dict[str, Any],
) -> _NoteLayer:
    # one text of the frame around the table, stacked with the others of its side
    if loc not in ("left", "center", "right"):
        raise ValueError(f"loc {loc!r}: use 'left', 'center' or 'right'")
    x = {"left": 0.0, "center": 0.5, "right": 1.0}[loc]
    y, dy, va = (0.0, -pad, "top") if side == "below" else (1.0, pad, "bottom")
    props.setdefault("ha", loc)
    props.setdefault("va", va)
    props.setdefault("fontsize", "small")
    kind = _WrapNoteLayer if wrap else _NoteLayer
    layer = kind(table.cells[:, :], text, (x, y), offset=(0, dy), **props)
    _STACK.setdefault(table, []).append(_Entry(layer, pad, side, role))
    return layer


class _WrapText(Text):
    """A text that breaks its lines between words at the width of the table.

    The width is that of the unit square of its transform: the drawn table, for
    a text on the table's transform. Lines are broken before each draw and each
    extent query, so ``tight_layout`` and the stack see the wrapped height.
    """

    _source = ""
    _drawing = False

    def set_text(self, s: Any) -> None:
        # Text.draw sets the drawn text and back again; that is not a new text
        if not self._drawing:
            self._source = "" if s is None else str(s)
        super().set_text(s)

    def _rewrap(self) -> None:
        trans = self.get_transform()
        width = trans.transform((1, 0))[0] - trans.transform((0, 0))[0]
        fig = self.get_figure(root=True)
        if fig is None or width <= 0:
            return
        prop = self.get_fontproperties()

        def measure(line: str) -> float:
            # text_to_path measures in points, without hinting
            w, _, _ = text_to_path.get_text_width_height_descent(line, prop, False)
            return w * fig.dpi / 72

        wrapped = "\n".join(
            _wrap_line(line, width, measure) for line in self._source.split("\n")
        )
        if wrapped != self.get_text():
            super().set_text(wrapped)

    def get_window_extent(self, renderer: Any = None, dpi: Any = None) -> Bbox:
        self._rewrap()
        return super().get_window_extent(renderer, dpi)

    def draw(self, renderer: Any) -> None:
        self._rewrap()
        self._drawing = True
        try:
            super().draw(renderer)
        finally:
            self._drawing = False


def _wrap_line(line: str, width: float, measure: Callable[[str], float]) -> str:
    # greedy: each word joins the line unless the line would grow past width
    words = line.split(" ")
    lines = [words[0]]
    for word in words[1:]:
        trial = f"{lines[-1]} {word}"
        if measure(trial) <= width:
            lines[-1] = trial
        else:
            lines.append(word)
    return "\n".join(lines)


class _Entry(NamedTuple):
    layer: TextLayer
    pad: float
    side: str
    role: str  # "title", "subtitle", "note", "footnotes" or "source"


# texts of the frame around each table, in the order added
_STACK: weakref.WeakKeyDictionary[Table, list[_Entry]] = weakref.WeakKeyDictionary()

# outward from the table on each side; texts of one rank keep the order added
_RANK = {
    "above": {"note": 0, "footnotes": 0, "subtitle": 1, "title": 2, "source": 2},
    # a caption stands right below the table, before the notes
    "below": {"title": 0, "subtitle": 1, "note": 2, "footnotes": 2, "source": 3},
}


class _NoteLayer(TextLayer):
    """A text of the frame, stacked outward from the table on its side."""

    _styles_table = False

    def update_positions(self) -> None:
        # the first text of the frame places all of them
        table = self.selection.get_table()
        live = _live(table)
        if live and live[0].layer is self:
            _restack(table)


class _WrapNoteLayer(_NoteLayer):
    """A text of the frame that wraps at the table's width."""

    _text_class = _WrapText


def _live(table: Table) -> list[_Entry]:
    stack = [
        e
        for e in _STACK.get(table, [])
        if e.layer.artists and e.layer.artist.get_figure(root=False)
    ]
    if table in _STACK:
        _STACK[table] = stack
    return stack


def _move_frame_text(table: Table, role: str, side: str) -> None:
    """Move the texts of a role to a side of the table."""
    va = "top" if side == "below" else "bottom"
    stack = _live(table)
    for i, entry in enumerate(stack):
        if entry.role == role and entry.side != side:
            x, _ = cast(Text, entry.layer.artist).get_position()
            entry.layer.set(va=va, position=(x, 0.0 if side == "below" else 1.0))
            stack[i] = _Entry(entry.layer, entry.pad, side, role)


def _restack(table: Table) -> None:
    # each text sits on the table's transform, shifted outward by the drawn
    # height of the texts nearer the table, so it follows the table and the
    # texts' sizes
    whole = table.cells[:, :].transform
    dpi = table.cells[:, :].get_figure().dpi_scale_trans
    inch = dpi.get_matrix()[0, 0]
    stack = _live(table)
    for side, sign in (("below", -1), ("above", 1)):
        texts = sorted(
            (e for e in stack if e.side == side), key=lambda e: _RANK[side][e.role]
        )
        edge = start = whole.transform((0, 0 if side == "below" else 1))[1]
        for entry in texts:
            shift = (edge - start) / inch + sign * entry.pad / 72
            text = entry.layer.artist
            text.set_transform(whole + ScaledTranslation(0, shift, dpi))
            box = text.get_window_extent()
            edge = box.y0 if side == "below" else box.y1


def annotate(
    selection: Selection,
    text: str,
    xy: tuple[float, float] = (0.5, 0.5),
    xytext: tuple[float, float] | None = None,
    textcoords: Any = None,
    arrowprops: dict | None = None,
    *,
    per: str = "block",
    **kwargs: Any,
) -> Selection:
    """Annotate a point of a selection with a text, as ``Axes.annotate``.

    Natural mode: switchable with ``per=``; one annotation per block by default.

    Parameters
    ----------
    selection : Selection
        Cells to point at.
    text : str
        Text of the annotation.
    xy : (float, float)
        Point to annotate, in selection coordinates.
    xytext : (float, float) or None
        Position of the text, in `textcoords`. If None, at `xy`.
    textcoords : str, Transform or None
        Coordinates of `xytext`, as in ``Axes.annotate`` (e.g. ``"offset
        points"``). If None, selection coordinates.
    arrowprops : dict or None
        Arrow from the text to `xy`, as in ``Axes.annotate``.
    per : {"block", "cell", "box"}
        Annotations to draw: one per rectangular block of adjacent selected
        cells, one per cell, or one on the box of the selection, gaps included,
        as in `shade`. `xy` is in the coordinates of each part.
    **kwargs
        Text properties and other keywords of ``Axes.annotate``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The layer, labelled ``"annotate"``, is in
        ``selection.layers``: one `LinkLayer` (its ``artist`` is the
        ``Annotation``), or a `LayerGroup` of one `LinkLayer` per annotation.
    """
    layers: list[Layer] = [
        LinkLayer(
            part,
            xy,
            text=text,
            xytext=xytext,
            textcoords=textcoords,
            # each Annotation keeps its own arrow properties
            arrowprops=None if arrowprops is None else dict(arrowprops),
            **kwargs,
        )
        for part in _parts(selection, per)
    ]
    _label(selection, layers, "annotate")
    return selection
