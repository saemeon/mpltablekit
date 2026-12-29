"""Cell marks: data bars, icons and images, one per cell, by the cell's value.

Each mark is a configuration of a base layer (`PatchLayer`, `PathLayer`,
`TextLayer`, `ImageLayer`) on the cell's ``Selection.transform``.
"""

from __future__ import annotations

import math
import os
from collections.abc import Callable, Hashable, Iterator, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
import pandas as pd
from matplotlib import colormaps, rcParams
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.offsetbox import (
    AnnotationBbox,
    DrawingArea,
    HPacker,
    OffsetBox,
    TextArea,
    VPacker,
)
from matplotlib.patches import Rectangle
from matplotlib.transforms import (
    Affine2D,
    ScaledTranslation,
    blended_transform_factory,
)

from .layers import (
    CellContent,
    ImageLayer,
    Layer,
    LayerGroup,
    PatchLayer,
    PathLayer,
    TextLayer,
)

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.colors import Colormap
    from matplotlib.transforms import Affine2DBase, Bbox
    from numpy.typing import ArrayLike

    from .grid import Selection
    from .layers import Pad

    _Image = ArrayLike | str | os.PathLike[str]

__all__ = ["data_bars", "delta_arrows", "icons", "images", "two_line"]


def _data_values(selection: Selection) -> list[Any]:
    """Return the data value of each selected cell; None outside the body."""
    # `values` gives header and label cells their labels; these verbs draw by data
    keys = selection.keys()
    values = [
        None if key is None else value
        for value, key in zip(selection.values, keys, strict=True)
    ]
    return values


def _numbers(selection: Selection) -> list[float]:
    data = pd.Series(_data_values(selection), dtype=object)
    values = pd.to_numeric(data, errors="coerce")
    numbers = [float(v) for v in values]
    return numbers


def _valued_cells(
    selection: Selection, values: Sequence[Any]
) -> Iterator[tuple[Selection, Any]]:
    """Yield each cell that has a value, with its item of `values`."""
    for position, value in zip(selection.positions, values, strict=True):
        if value is None or pd.isna(value):
            continue
        yield replace(selection, positions=(position,)), value


def _color_scale(
    values: Sequence[float],
    cmap: str | Colormap | None,
    norm: Normalize | None,
    limits: tuple[float | None, float | None] = (None, None),
) -> ScalarMappable | None:
    """Return the colour scale of `values`, or None without a `cmap` and `norm`."""
    if cmap is None and norm is None:
        return None
    # None is the default colormap, as get_cmap(None) gives it; the stub refuses None
    colors = colormaps.get_cmap(rcParams["image.cmap"] if cmap is None else cmap)
    norm = Normalize(*limits) if norm is None else norm
    finite = [v for v in values if not math.isnan(v)]
    if finite:
        # as matplotlib does: only the limits that are not set
        norm.autoscale_None(finite)
    return ScalarMappable(norm=norm, cmap=colors)


def data_bars(
    selection: Selection,
    *,
    vmin: float | None = None,
    vmax: float | None = None,
    color: Any = "0.75",
    negative_color: Any = "#e4a9a7",
    height: float = 0.6,
    pad: float = 2,
    zero_line: bool = True,
    cmap: str | Colormap | None = None,
    norm: Normalize | None = None,
    in_layout: bool = False,
    loc: str = "left",
    width: float = 40,
    **props: Any,
) -> Selection:
    """Draw a bar inside each cell, its length by the cell's value.

    Natural mode: per cell; one bar in each cell, no ``per=``.

    All bars share one scale, from `vmin` to `vmax`. A bar starts at zero, so a
    negative value draws to the left of zero. The bars sit above the cell fills
    and below the cell texts, so the texts stay readable; a light `color` keeps
    the contrast. With `in_layout` the bars stand beside the texts.

    Parameters
    ----------
    selection : Selection
        Cells to draw in. Cells without a numeric value (missing, NaN, header or
        label cells) get no bar.
    vmin, vmax : float or None
        Ends of the scale at the left and the right edge of each cell. If None,
        the limits of `norm`, else the smallest (largest) value of the
        selection; extended to include 0. Bars beyond the scale stop at the cell edge.
    color : color
        Fill colour of a bar for a value of 0 or more.
    negative_color : color
        Fill colour of a bar for a negative value.
    height : float
        Height of a bar, as a fraction of the row height; the bar is centred.
    pad : float
        Space between the bar's scale and the left and right cell edges, in
        points.
    zero_line : bool
        If True and the scale has values on both sides of 0, draw a vertical line
        through 0 in each cell with a value.
    cmap : str or matplotlib.colors.Colormap or None
        Colormap that colours each bar by its value, instead of `color` and
        `negative_color`. If None, ``rcParams["image.cmap"]`` with a `norm`, and
        no colour scale without one.
    norm : matplotlib.colors.Normalize or None
        Value scale of the colours and, without `vmin` and `vmax`, of the
        lengths. Give the same one to `heat`, `data_bars` and `icons` to share
        a scale. If None, a `cmap` runs from `vmin` to `vmax`, or over the values
        of the selection. Limits that a norm does not have are set from the
        selection.
    in_layout : bool
        If True, each bar stands beside a copy of its cell's text, and the column
        makes room for both. The copy is a `CellContent` that replaces the cell
        text. It takes the text and its colour and font when the verb is called,
        and the cell font size and horizontal alignment at each draw. So style
        the cells first, then call the verb; a later text key on these cells
        raises. If False, the bar runs over the full cell, under the text.
    loc : {"left", "right"}
        Side of the text the bar stands on; only with `in_layout`.
    width : float
        Width of the scale from `vmin` to `vmax`, in points at matplotlib's
        default font size (see `CellContent`); only with `in_layout`.
    **props
        Patch properties of each bar, as ``Patch.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["data_bars"]`` holds a
        `LayerGroup` of one `PatchLayer` per bar, labelled ``"bars"``, then one
        `PathLayer` per zero line, labelled ``"zero_lines"``; ``group["bars"]``
        and ``group["zero_lines"]`` hold the two kinds apart. With `in_layout`,
        ``group["texts"]`` holds one `CellContent` per body cell. With `cmap` or
        `norm`, ``group.mappable`` holds the colour scale for
        ``Figure.colorbar``.

    Raises
    ------
    ValueError
        If the selection has no numeric value and `vmin` or `vmax` is None, or if
        `loc` is not one of its options. With `in_layout` True, a later
        `Selection.set` on a cell with a bar raises for a text key other than
        ``ha`` and ``fontsize``, as for `icons`.
    """
    if loc not in ("left", "right"):
        raise ValueError(f"loc {loc!r}: use 'left' or 'right'")
    numbers = _numbers(selection)
    finite = [v for v in numbers if not math.isnan(v)]
    if not finite and (vmin is None or vmax is None):
        raise ValueError("the selection holds no numeric value; give vmin and vmax")
    scale = _color_scale(numbers, cmap, norm, (vmin, vmax))
    ends = finite
    if norm is not None and norm.vmin is not None and norm.vmax is not None:
        ends = [float(norm.vmin), float(norm.vmax)]
    low = min(0.0, *ends) if vmin is None else float(vmin)
    high = max(0.0, *ends) if vmax is None else float(vmax)
    span = high - low if high > low else 1.0

    def frac(value: float) -> float:
        return float(np.clip((value - low) / span, 0, 1))

    zero = frac(0.0)
    props.setdefault("edgecolor", "none")
    props.setdefault("linewidth", 0)
    bottom = (1 - height) / 2
    bars: list[Layer] = []
    lines: list[Layer] = []
    texts: list[Layer] = []
    strips: dict[tuple[int, int], Any] = {}
    if in_layout:
        # a cell without a bar keeps its text in line with the others
        for position, key in zip(selection.positions, selection.keys(), strict=True):
            if key is not None:
                one = replace(selection, positions=(position,))
                text = _BarText(one, loc, width, pad)
                text.set_label("texts")
                texts.append(text)
                strips[position] = text.strip
    for cell, value in _valued_cells(selection, numbers):
        x0, x1 = sorted((zero, frac(value)))
        patch = Rectangle((x0, bottom), x1 - x0, height)
        fill = negative_color if value < 0 else color
        if scale is not None:
            fill = cast(Any, scale).to_rgba(value)
        bar = PatchLayer(cell, patch, pad=(-pad, 0), facecolor=fill, **props)
        bar.set_label("bars")
        strip = strips.get(cell.positions[0])
        if strip is not None:
            bar.set(transform=strip)
        bars.append(bar)
        if zero_line and low < 0 < high:
            xy = [(zero, 0.0), (zero, 1.0)]
            line = PathLayer(cell, xy, pad=(-pad, 0), color="0.35", linewidth=0.8)
            line.set_label("zero_lines")
            if strip is not None:
                line.set(transform=strip)
            lines.append(line)
    group = LayerGroup(selection, [*bars, *lines, *texts], label="data_bars")
    group.mappable = scale
    return selection


def _icon_layers(
    selection: Selection,
    pick: Any,
    loc: str,
    offset: float,
    in_layout: bool,
    align: str,
    verb: str,
    props: dict[str, Any],
) -> LayerGroup:
    if loc not in ("left", "right"):
        raise ValueError(f"loc {loc!r}: use 'left' or 'right'")
    if align not in ("text", "edge"):
        raise ValueError(f"align {align!r}: use 'text' or 'edge'")
    x, dx = (0.0, offset) if loc == "left" else (1.0, -offset)
    if not in_layout:
        props.setdefault("ha", loc)
    layers: list[Layer] = []
    for cell, value in _valued_cells(selection, _numbers(selection)):
        mark = pick(value)
        if mark is None:
            continue
        glyph, color = mark
        style = props if color is None else {**props, "color": color}
        if in_layout:
            # a TextArea places its text by its own alignment, so no alignment here
            drop = {"ha", "va", "horizontalalignment", "verticalalignment"}
            area = {k: v for k, v in style.items() if k not in drop}
            icon = TextArea(glyph, textprops=area)
            layer = _beside_text(cell, icon, loc, offset, align)
            # `Selection.set` refuses text keys that the copy does not follow
            cast(Any, layer)._mtk_text_copy = verb
            layers.append(layer)
        else:
            layers.append(TextLayer(cell, glyph, (x, 0.5), offset=(dx, 0), **style))
    group = LayerGroup(selection, layers)
    return group


def _text_copy(cell: Selection) -> TextArea:
    """Return the text of a cell as an offsetbox, in its colour and font."""
    text = cell.get_table().backend.cell(*cell.positions[0]).get_text()
    if not isinstance(cell.get_table()._shown_content(*cell.positions[0]), str):
        msg = f"a layer cannot copy the text {text.get_text()!r}, which has parts"
        raise ValueError(msg)
    font = text.get_fontproperties().copy()
    # at the default size, so the copy takes the cell font size (CellContent)
    font.set_size(rcParams["font.size"])
    words = TextArea(
        cell.texts[0], textprops={"fontproperties": font, "color": text.get_color()}
    )
    return words


def _beside_text(
    cell: Selection, mark: OffsetBox, loc: str, sep: float, align: str
) -> CellContent:
    """Return a content layer of a mark beside a copy of the cell's text."""
    words = _text_copy(cell)
    if align == "edge":
        holder = VPacker(children=[words])
        children: list[Artist] = [mark, holder] if loc == "left" else [holder, mark]
        box = HPacker(children=children, sep=sep, align="baseline")
        return _EdgeContent(cell, box, holder, loc)
    pair: list[Artist] = [mark, words] if loc == "left" else [words, mark]
    box = HPacker(children=pair, sep=sep, align="baseline")
    return CellContent(cell, box)


class _EdgeContent(CellContent):
    """A content layer of a mark at the cell edge and a text by its alignment.

    The box is a mark and a holder of the text, side by side. At each draw the
    holder widens to fill the padded cell, and places the text by the cell
    text's alignment, so marks of one column line up at the edge.
    """

    def __init__(
        self, selection: Selection, box: HPacker, holder: VPacker, loc: str
    ) -> None:
        self._holder = holder
        self._loc = loc
        super().__init__(selection, box)

    def _box_bbox(self, renderer) -> Bbox:
        # measure at the box's own width: the holder widens for the draw only
        self._holder.width = None
        return super()._box_bbox(renderer)

    def _place_box(self, renderer) -> None:
        """Widen the holder to the padded cell and anchor the box at the edge."""
        self._follow_font()
        width = self._box_bbox(renderer).width
        ha = self._cell_text().get_horizontalalignment()
        align: Literal["left", "center", "right"] = (
            "center" if ha == "center" else "right" if ha == "right" else "left"
        )
        self._holder.align = align
        row, col = self.selection.positions[0]
        pads = self.selection.get_table()._content_pads(row, col, renderer)
        left, right, rise = pads
        (x0, _), (x1, _) = self.selection.transform.transform([(0, 0.5), (1, 0.5)])
        extra = max(x1 - x0 - left - right - width, 0.0)
        # a packer's width is in display units, its pad and sep in points
        self._holder.width = self._holder.get_bbox(renderer).width + extra
        side = -1 if self._loc == "left" else 1
        half = (width + extra) / 2
        to_pt = 72 / self.selection.get_figure().dpi
        artist = cast(AnnotationBbox, self.artist)
        artist.xy = (0.5 + side / 2, 0.5)
        dx = left + half if side == -1 else -right - half
        artist.xybox = (dx * to_pt, rise * to_pt)


class _BarText(_EdgeContent):
    """A copy of a cell's text that leaves room for a bar beside it.

    `strip` is the transform of the bar: x from 0 to 1 over the room, y from 0 to
    1 over the row. The room scales with the cell font size.
    """

    def __init__(self, cell: Selection, loc: str, width: float, pad: float) -> None:
        self._room = DrawingArea(width, 0)
        self._width = width
        self._default_pt = float(rcParams["font.size"])
        self._em = Affine2D()
        holder = VPacker(children=[_text_copy(cell)])
        pair: list[Artist] = (
            [self._room, holder] if loc == "left" else [holder, self._room]
        )
        # the cell's transform is a BboxTransformTo, an affine transform
        anchor = cast("Affine2DBase", cell.transform)
        x, start = (0.0, pad) if loc == "left" else (1.0, -pad)
        shift = 0.0 if loc == "left" else -1.0
        along = (
            Affine2D().translate(shift, 0).scale(width)
            + self._em
            + Affine2D().translate(start, 0).scale(1 / 72)
            + cell.get_figure().dpi_scale_trans
            + ScaledTranslation(x, 0, anchor)
        )
        self.strip = blended_transform_factory(along, anchor)
        super().__init__(cell, HPacker(children=pair, sep=5), holder, loc)
        self._mtk_text_copy = "data_bars"

    def _follow_font(self) -> float:
        size = super()._follow_font()
        scale = size / self._default_pt
        self._room.width = self._width * scale
        self._em.clear().scale(scale)
        return size


def icons(
    selection: Selection,
    thresholds: Sequence[float],
    glyphs: Sequence[str],
    *,
    colors: Sequence[Any] | None = None,
    loc: str = "left",
    offset: float = 3,
    in_layout: bool = False,
    align: str = "text",
    cmap: str | Colormap | None = None,
    norm: Normalize | None = None,
    **props: Any,
) -> Selection:
    """Draw an icon in each cell, chosen by the class of the cell's value.

    Natural mode: per cell; one icon in each cell, no ``per=``.

    The thresholds split the values into classes, as ``numpy.digitize``: a value
    below ``thresholds[0]`` is in the first class, a value equal to a threshold
    is in the class above it.

    Parameters
    ----------
    selection : Selection
        Cells to mark. Cells without a numeric value get no icon.
    thresholds : sequence of float
        Class limits, increasing.
    glyphs : sequence of str
        Glyph of each class, from the lowest; one more than `thresholds`. Any
        text works, e.g. ``"●"``, ``"▲"`` or ``"★★☆"``; the font must have the
        glyph.
    colors : sequence of color or None
        Colour of each class, from the lowest. If None, the text colour.
    loc : {"left", "right"}
        Side of the cell the icon sits on; in the layout, the side of the
        text.
    offset : float
        Space between the cell edge and the icon, in points; in the layout,
        between the icon and the text (the least space with ``align="edge"``), in
        points at matplotlib's default font size (see `CellContent`).
    in_layout : bool
        If True, each icon and a copy of its cell's text form a `CellContent`
        that replaces the cell text: the column makes room for both. The copy
        takes the text and its colour and font when the verb is called, and
        the cell font size and horizontal alignment at each draw. So style the
        cells first, then call the verb; a later text key on these cells
        raises. If False, the icon draws over the cell at its edge, and no
        room is made.
    align : {"text", "edge"}
        Place of the icon in the layout. If "text", the icon sits beside the
        text, and the pair sits where the text would. If "edge", the icon
        sits at the padded cell edge on the side `loc` gives, and the text sits
        by its own alignment in the rest of the cell, so the icons of a
        column line up. Both make the same room. Without `in_layout`, the
        icon is always at the edge, and `align` has no effect.
    cmap : str or matplotlib.colors.Colormap or None
        Colormap that colours each icon by its value, instead of `colors`. If
        None, ``rcParams["image.cmap"]`` with a `norm`, and no colour scale
        without one.
    norm : matplotlib.colors.Normalize or None
        Value scale of the colours; give the same one to `heat`, `data_bars` and
        `icons` to share a scale. If None, a `cmap` runs over the values of the
        selection. Limits that a norm does not have are set from the selection.
    **props
        Text properties of each icon, as ``Text.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["icons"]`` holds a
        `LayerGroup` of one `TextLayer` per icon, or one `CellContent` per icon
        in the layout. With `cmap` or `norm`, its ``mappable`` holds the colour
        scale for ``Figure.colorbar``.

    Raises
    ------
    ValueError
        If `glyphs` is not one longer than `thresholds`, if `colors` is not as
        long as `glyphs` or is given with a `cmap` or `norm`, or if `loc` or
        `align` is not one of its options.
        With `in_layout` True, a later `Selection.set` on a cell with an icon
        raises for a text key other than ``ha`` and ``fontsize`` (also
        `Selection.bold`, `Selection.italic` and `Selection.color`), since it
        would change only the hidden cell text.
    """
    if len(glyphs) != len(thresholds) + 1:
        msg = (
            f"give one icon more than thresholds: {len(thresholds)} thresholds, "
            f"{len(glyphs)} icons"
        )
        raise ValueError(msg)
    if colors is not None and len(colors) != len(glyphs):
        raise ValueError(f"give one colour per icon: {len(glyphs)} icons")
    if colors is not None and (cmap is not None or norm is not None):
        raise ValueError("give the icons colors, or a cmap and norm, not both")
    limits = np.asarray(thresholds, dtype=float)
    scale = _color_scale(_numbers(selection), cmap, norm)

    def pick(value: float) -> tuple[str, Any]:
        k = int(np.digitize(value, limits))
        if scale is not None:
            return glyphs[k], cast(Any, scale).to_rgba(value)
        return glyphs[k], None if colors is None else colors[k]

    group = _icon_layers(selection, pick, loc, offset, in_layout, align, "icons", props)
    group.set_label("icons")
    group.mappable = scale
    return selection


def delta_arrows(
    selection: Selection,
    *,
    up: str = "▲",
    down: str = "▼",
    colors: tuple[Any, Any] = ("#4a7ab5", "#c0504d"),
    loc: str = "left",
    offset: float = 3,
    in_layout: bool = False,
    align: str = "text",
    **props: Any,
) -> Selection:
    """Draw an up or a down arrow in each cell, by the sign of the cell's value.

    Natural mode: per cell; one arrow in each cell, no ``per=``.

    A value of 0 gets no arrow.

    Parameters
    ----------
    selection : Selection
        Cells to mark, e.g. a column of changes. Cells without a numeric value
        get no arrow.
    up, down : str
        Glyphs for a positive and a negative value.
    colors : (color, color)
        Colours for a positive and a negative value.
    loc : {"left", "right"}
        Side of the cell the arrow sits on; in the layout, the side of the
        text.
    offset : float
        Space between the cell edge and the arrow, in points; in the layout,
        between the arrow and the text (the least space with ``align="edge"``), in
        points at matplotlib's default font size (see `CellContent`).
    in_layout : bool
        If True, each arrow and a copy of its cell's text form a `CellContent`
        that replaces the cell text: the column makes room for both. The copy
        takes the text and its colour and font when the verb is called, and
        the cell font size and horizontal alignment at each draw. So style the
        cells first, then call the verb; a later text key on these cells
        raises. If False, the arrow draws over the cell at its edge, and no
        room is made.
    align : {"text", "edge"}
        Place of the arrow in the layout. If "text", the arrow sits beside the
        text, and the pair sits where the text would. If "edge", the arrow
        sits at the padded cell edge on the side `loc` gives, and the text sits
        by its own alignment in the rest of the cell, so the arrows of a
        column line up. Both make the same room. Without `in_layout`, the
        arrow is always at the edge, and `align` has no effect.
    **props
        Text properties of each arrow, as ``Text.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["delta_arrows"]`` holds
        a `LayerGroup` of one `TextLayer` per arrow, or one `CellContent` per
        arrow in the layout.

    Raises
    ------
    ValueError
        If `loc` or `align` is not one of its options. With `in_layout` True, a
        later `Selection.set` on a cell with an arrow raises for a text key
        other than ``ha`` and ``fontsize`` (also `Selection.bold`,
        `Selection.italic` and `Selection.color`), since it would change only
        the hidden cell text.
    """

    def pick(value: float) -> tuple[str, Any] | None:
        if value > 0:
            return up, colors[0]
        if value < 0:
            return down, colors[1]
        return None

    group = _icon_layers(
        selection, pick, loc, offset, in_layout, align, "delta_arrows", props
    )
    group.set_label("delta_arrows")
    return selection


def images(
    selection: Selection,
    mapping: Mapping[Any, _Image] | pd.Series | Callable[[Any], _Image | None],
    *,
    pad: Pad = 0,
    aspect: Literal["equal", "auto"] = "equal",
    in_layout: bool = False,
    **props: Any,
) -> Selection:
    """Draw an image in each cell, chosen by the cell's value.

    Natural mode: per cell; one image in each cell, no ``per=``.

    The images sit above the cell fills and below the cell edges and texts. To
    show only the image, pass ``in_layout=True``: the image replaces the cell
    text and its column makes room for it.

    Parameters
    ----------
    selection : Selection
        Cells to draw in. Cells without a data value (missing, or header and
        label cells) get no image.
    mapping : dict, Series or callable
        Image of each value, as ``Series.map`` takes it: a dict or a Series from
        value to image, or a function of the value that returns an image. An
        image is anything `ImageLayer` takes. A value not in the dict or Series,
        or a function result of None, draws no image.
    pad : float or (float, float)
        Space added on each side of each cell, in points; negative values
        shrink.
    aspect : {"equal", "auto"}
        If "equal", each image keeps its aspect ratio, centred in its cell. If
        "auto", it fills the cell.
    in_layout : bool
        If True, each image is a content layer (`ImageLayer`): it hides the
        cell text, and with ``aspect="equal"`` its column is at least as wide
        as the image at the row's set height. Cells without an image keep
        their text.
    **props
        Image properties of each image, as ``AxesImage.set``.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["images"]`` holds a
        `LayerGroup` of one `ImageLayer` per image, each labelled ``"image"``.
    """

    def pick(value: Any) -> _Image | None:
        if isinstance(mapping, Mapping | pd.Series):
            # ty narrows a Mapping by isinstance to one of unknown values
            return cast("_Image | None", mapping.get(value))
        return mapping(value)

    layers = []
    for cell, value in _valued_cells(selection, _data_values(selection)):
        image = pick(value)
        if image is None:
            continue
        layer = ImageLayer(
            cell, image, pad=pad, aspect=aspect, in_layout=in_layout, **props
        )
        layers.append(layer)
    LayerGroup(selection, layers, label="images")
    return selection


class _TwoLines(CellContent):
    """A copy of a cell's text over a second line, by the cell's alignment."""

    def __init__(self, cell: Selection, second: str, sep: float, props: Any) -> None:
        lines: list[Artist] = [_text_copy(cell), TextArea(second, textprops=props)]
        self._lines = VPacker(children=lines, sep=sep)
        super().__init__(cell, self._lines)
        self._mtk_text_copy = "two_line"

    def _place_box(self, renderer) -> None:
        ha = self._cell_text().get_horizontalalignment()
        self._lines.align = ha if ha in ("left", "right") else "center"
        super()._place_box(renderer)


def two_line(
    selection: Selection,
    second: str | Sequence[Any] | Mapping[Hashable, Any] | Callable[[Any], Any],
    *,
    sep: float = 2,
    **props: Any,
) -> Selection:
    """Write a second, smaller line under the text of each cell.

    Natural mode: per cell; one second line in each cell, no ``per=``.

    The rows and columns make room for both lines. The first line is a copy of the
    cell's text: it takes the text and its colour and font when the verb is
    called, and the cell font size and horizontal alignment at each draw. So
    style the cells first, then call the verb; a later text key on these cells
    raises.

    Parameters
    ----------
    selection : Selection
        Cells to write in.
    second : str, sequence, mapping or callable
        Second line: one text for all cells; one per cell, in the order of
        ``selection.positions``, e.g. a column of the data; a mapping of cell
        values to texts; or a function of the cell value. A cell whose second
        line is missing (None or NaN) or empty stays as it is.
    sep : float
        Space between the lines, in points at matplotlib's default font size
        (see `CellContent`).
    **props
        Text properties of the second line, as ``Text.set``. Without them it is
        grey, in a ``"small"`` font.

    Returns
    -------
    Selection
        `selection`, so verbs chain. ``selection.layers["two_line"]`` holds a
        `LayerGroup` of one `CellContent` per cell with a second line.

    Raises
    ------
    ValueError
        If a sequence does not hold one text per cell. After the verb, a
        `Selection.set` on these cells raises for a text key other than ``ha``
        and ``fontsize``, as for `icons`.

    Examples
    --------
    >>> t.loc[:, "City"].two_line(cities["Country"])
    """
    values = selection.values
    if isinstance(second, str):
        lines: list[Any] = [second] * len(values)
    elif isinstance(second, Mapping):
        lines = [second.get(value) for value in values]
    elif callable(second):
        lines = [cast(Any, second)(value) for value in values]
    else:
        lines = list(second)
    if len(lines) != len(values):
        msg = (
            f"second holds {len(lines)} texts; the selection holds {len(values)} cells"
        )
        raise ValueError(msg)
    if "size" not in props:
        props.setdefault("fontsize", "small")
    if "c" not in props:
        props.setdefault("color", "0.45")
    layers = [
        _TwoLines(cell, str(line), sep, dict(props))
        for cell, line in _valued_cells(selection, lines)
        if str(line)
    ]
    LayerGroup(selection, layers, label="two_line")
    return selection
