"""Row heights and column widths kept in em, laid out at each draw.

An em is the table's base font size: the ``fontsize`` given to `table`, else the
back end's default. It does not follow the auto font size, which depends on the
widths. `layout` turns the sizes into cell sizes before matplotlib positions the
cells; with a ``bbox`` it then scales them to fill the box.
"""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Sequence
from typing import Any

from matplotlib.text import Text

#: Height of a row with one line of text, in em.
ROW_EM = 1.2


@dataclasses.dataclass
class Sizes:
    """Sizes of one table, in em, and its sizes as last drawn.

    One plain record per table (``Table._sizes``), which an export can read.

    Attributes
    ----------
    fontsize : float
        Base font size, in points: one em.
    label_cols : tuple of int
        Drawn row-label columns. Without a set width they fit their texts.
    rows : dict
        Drawn row -> its least height, a multiple of the base row height.
    cols : dict
        Drawn column -> its width, in em.
    label_space : float
        Extra width of the last fitted label column, in em.
    names : dict
        Drawn column -> its name in warnings, e.g. the data column label.
    overflow : str or None
        Why the columns of the last layout do not fit the box; None if they fit.
        `warn_overflow` warns with it when the figure is saved or shown.
    indent : float or None
        Indent step of the row style, in em of the label font size; None without
        a row style.
    span_texts : dict
        Drawn row -> texts over several cells of that row, whose lines count for
        its height.
    content : dict
        Drawn cell ``(row, col)`` -> the content layers on it (layers in the
        layout), in the order added. Their requests count for the sizes, and the
        cell text is hidden.
    decimals : list
        Groups of texts aligned on their decimal marks (`_decimals.Group`),
        measured at each layout.
    rows_px, cols_px : list of float
        Row heights and column widths of the last layout, in pixels, before a
        ``bbox`` scales them or an alignment places the cells.
    rows_pt, cols_pt : list of float
        Row heights and column widths as last drawn, in points, after all
        placement.
    box : tuple of float or None
        Table box as last drawn, ``(x0, y0, x1, y1)`` in figure fractions.
    """

    fontsize: float
    label_cols: tuple[int, ...] = ()
    rows: dict[int, float] = dataclasses.field(default_factory=dict)
    cols: dict[int, float] = dataclasses.field(default_factory=dict)
    label_space: float = 0.0
    names: dict[int, str] = dataclasses.field(default_factory=dict)
    overflow: str | None = None
    indent: float | None = None
    span_texts: dict[int, list[Text]] = dataclasses.field(default_factory=dict)
    content: dict[tuple[int, int], list[Any]] = dataclasses.field(default_factory=dict)
    decimals: list[Any] = dataclasses.field(default_factory=list)
    rows_px: list[float] = dataclasses.field(default_factory=list)
    cols_px: list[float] = dataclasses.field(default_factory=list)
    rows_pt: list[float] = dataclasses.field(default_factory=list)
    cols_pt: list[float] = dataclasses.field(default_factory=list)
    box: tuple[float, float, float, float] | None = None


def of(t: Any) -> Sizes:
    """Return the sizes of a `Table`; raise if its back end places its own cells."""
    sizes = getattr(t.backend, "sizes", None)
    if sizes is None:
        msg = f"{type(t.backend).__name__} places its own cells; it has no sizes"
        raise NotImplementedError(msg)
    return sizes


def layout(table: Any, renderer) -> None:
    """Set the cell sizes of a matplotlib or blume table from its `Sizes`.

    Widths: a set width stays; label columns fit their texts (plus the label
    space). With a fixed font size the other columns get at least the width
    their texts need and share the rest of the box width (`share_width`); if
    they need more than the box, each keeps its need and a warning says so. With
    the auto font size they share the rest equally and the font shrinks to fit.
    Heights: the base row height times a set factor; a row with a text of
    several lines is at least as high as that text needs.

    Content layers count next to the cell texts: a layer on one column asks for
    a width (`Layer.get_required_width`), then a layer on one row asks for a
    height for the width of its cells (`Layer.get_required_height`).
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    ax = table.axes
    if sizes is None or ax is None or not ax.bbox.width or not ax.bbox.height:
        return
    cells = table.get_celld()
    n_rows = 1 + max(row for row, _ in cells)
    n_cols = 1 + max(col for _, col in cells)
    em = renderer.points_to_pixels(sizes.fontsize)
    auto = table._autoFontsize
    if auto:
        # the auto font size only shrinks: start each layout from the base size
        for cell in cells.values():
            cell.set_fontsize(sizes.fontsize)

    for group in sizes.decimals:
        group.update(renderer)

    content = _content_layers(sizes)
    asked: dict[int, float] = {}
    for layer in content:
        layer_cols = layer.selection.cols
        if len(layer_cols) == 1:
            width = layer.get_required_width(renderer)
            asked[layer_cols[0]] = max(asked.get(layer_cols[0], 0.0), width)

    def need(col: int) -> float:
        return max(required_width(cells, col, n_rows, renderer), asked.get(col, 0.0))

    widths: dict[int, float] = {}
    for col in range(n_cols):
        if col in sizes.cols:
            widths[col] = sizes.cols[col] * em
        elif col in sizes.label_cols:
            space = sizes.label_space * em if col == sizes.label_cols[-1] else 0.0
            widths[col] = need(col) + space
    rest = [col for col in range(n_cols) if col not in widths]
    sizes.overflow = None
    if rest:
        box = _box_width(table) * ax.bbox.width
        free = box - sum(widths.values())
        if auto:
            # the auto font size shrinks the texts to fit equal shares
            widths.update(dict.fromkeys(rest, max(free, 0.0) / len(rest)))
        else:
            needs = {col: need(col) for col in rest}
            if sum(needs.values()) <= free:
                widths.update(share_width(needs, free))
            else:
                widths.update(needs)
                sizes.overflow = _overflow(sizes, needs, free, em)

    base = ROW_EM * em
    heights = []
    for row in range(n_rows):
        texts = [cells[row, col].get_text() for col in range(n_cols)]
        texts += sizes.span_texts.get(row, [])
        extra = max((extra_height(text, renderer) for text in texts), default=0.0)
        height = sizes.rows.get(row, 1.0) * base
        if extra:
            height = max(height, base + extra)
        heights.append(height)
    for layer in content:
        layer_rows = layer.selection.rows
        if len(layer_rows) == 1:
            width = sum(widths[col] for col in layer.selection.cols)
            asked_height = layer.get_required_height(renderer, width)
            heights[layer_rows[0]] = max(heights[layer_rows[0]], asked_height)

    for (row, col), cell in cells.items():
        cell.set_width(widths[col] / ax.bbox.width)
        cell.set_height(heights[row] / ax.bbox.height)
    sizes.rows_px = heights
    sizes.cols_px = [widths[col] for col in range(n_cols)]


def _content_layers(sizes: Sizes) -> list[Any]:
    """Return the content layers of a table, each once, in the order added."""
    found: dict[int, Any] = {}
    for layers in sizes.content.values():
        for layer in layers:
            found.setdefault(id(layer), layer)
    return list(found.values())


def required_width(cells: dict, col: int, n_rows: int, renderer) -> float:
    """Return the width the texts of a drawn column need, in display units."""
    widths = [
        cells[row, col]._mtk_required_width(renderer)
        for row in range(n_rows)
        if (row, col) in cells
    ]
    return max(widths, default=0.0)


def share_width(needs: dict[int, float], free: float) -> dict[int, float]:
    """Share a width among columns, each at least its need.

    Columns that need more than an equal share get their need; the others share
    what is left equally. With needs that fit in `free`, the widths sum to `free`.

    Parameters
    ----------
    needs : dict
        Column -> the width its texts need.
    free : float
        Width to share, in the unit of `needs`.
    """
    widths: dict[int, float] = {}
    left = dict(needs)
    while left:
        share = (free - sum(widths.values())) / len(left)
        wide = {col: width for col, width in left.items() if width > share}
        if not wide:
            widths.update(dict.fromkeys(left, share))
            break
        widths.update(wide)
        for col in wide:
            del left[col]
    return widths


def align_decimals(table: Any, renderer: Any) -> None:
    """Measure the decimal alignment of a table again, at the drawn font sizes."""
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    for group in sizes.decimals if sizes is not None else ():
        group.update(renderer)


def warn_overflow(table: Any) -> None:
    """Warn if the columns of a table's last layout do not fit its box.

    Run at a draw, not at each layout: a layout for a tight layout may see an
    axes that is narrower than the one drawn. It warns only when the figure is
    saved (also for a notebook) or drawn in a window: any other draw may only
    measure, before the figure gets its size.
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    fig = table.get_figure(root=True)
    if sizes is None or not sizes.overflow or fig is None:
        return
    canvas = fig.canvas
    in_window = canvas.manager is not None and canvas.required_interactive_framework
    if canvas.is_saving() or in_window:
        warnings.warn(sizes.overflow, UserWarning, stacklevel=2)


def _overflow(sizes: Sizes, needs: dict[int, float], free: float, em: float) -> str:
    # name the columns that need more than an equal share of the free width
    share = max(free, 0.0) / len(needs)
    wide = [col for col, width in needs.items() if width > share] or list(needs)
    names = ", ".join(sizes.names.get(col, f"column {col}") for col in wide)
    msg = (
        f"the table does not fit its box: its columns need "
        f"{sum(needs.values()) / em:.1f} em, {max(free, 0.0) / em:.1f} em is free "
        f"(widest: {names}); texts may overlap. Use a smaller fontsize, a wider "
        "bbox or axes, or shorter texts"
    )
    return msg


def record(table: Any, renderer) -> None:
    """Record the drawn row heights, column widths and box of a table.

    Run after every placement of the cells (a ``bbox``, an alignment).
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    fig = table.get_figure(root=True)
    if sizes is None or fig is None or not sizes.rows_px:
        return
    cells = table.get_celld()
    n_rows, n_cols = len(sizes.rows_px), len(sizes.cols_px)
    extents = {key: cell.get_window_extent(renderer) for key, cell in cells.items()}
    to_pt = 72 / fig.dpi
    sizes.rows_pt = [extents[row, 0].height * to_pt for row in range(n_rows)]
    sizes.cols_pt = [extents[0, col].width * to_pt for col in range(n_cols)]
    x0 = min(e.x0 for e in extents.values())
    y0 = min(e.y0 for e in extents.values())
    x1 = max(e.x1 for e in extents.values())
    y1 = max(e.y1 for e in extents.values())
    (fx0, fy0), (fx1, fy1) = fig.transFigure.inverted().transform([(x0, y0), (x1, y1)])
    sizes.box = (float(fx0), float(fy0), float(fx1), float(fy1))


def extra_height(text: Text, renderer) -> float:
    """Return how much higher a text of several lines is than its first line.

    In pixels; 0 for a text of one line or a hidden text.
    """
    content = text.get_text()
    if "\n" not in content or not text.get_visible():
        return 0.0
    fig = text.get_figure(root=True)
    if fig is None:
        return 0.0
    first = Text()
    first.update_from(text)
    first.set_figure(fig)
    first.set_text(content.split("\n", 1)[0])
    full = text.get_window_extent(renderer).height
    extra = full - first.get_window_extent(renderer).height
    return max(extra, 0.0)


def _box_width(table: Any) -> float:
    # the table fills its bbox, else the axes width
    bbox = table._bbox
    if bbox is None:
        return 1.0
    return bbox.width if hasattr(bbox, "width") else bbox[2]


__all__: Sequence[str] = []
