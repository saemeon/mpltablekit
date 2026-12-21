"""Align a table's columns or rows to values in a coordinate system.

The table is placed again each time matplotlib lays it out, so it follows figure
resizing, changes of the axis limits and the layout of a table it follows.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, cast

import numpy as np
from matplotlib.axes import Axes
from matplotlib.category import StrCategoryConverter
from matplotlib.container import BarContainer
from matplotlib.transforms import Transform

from . import _backend, _sizes
from ._select.spec import Region
from ._table import Table

if TYPE_CHECKING:
    from matplotlib.table import Cell
    from matplotlib.table import Table as MplTable

__all__ = ["align_below", "align_beside", "align_columns", "align_rows"]

# (start, end) in display coordinates, per drawn row or column
_Span = tuple[float, float]
_SIDES = {"x": ("below", "above"), "y": ("left", "right")}


def align_columns(
    t: Table,
    to: Axes | Table | Transform,
    edges: Sequence[Any] | None = None,
    *,
    side: str | None = None,
    pad: float = 4,
) -> None:
    """Place each data column of a table between two edges in a coordinate system.

    Each data column is aligned on its own: it spans two neighbouring edges, so it
    sits under its bar, month or category, or under a column of another table. The
    edges are values in `to`: the data of an axes (numbers, dates or categories),
    the drawn columns of another table, or a matplotlib transform, such as
    ``fig.transFigure``. Row heights and the widths of the label columns are the
    table's own, in points (see `table`). The table is placed again at each layout:
    it follows figure resizing, changes of the limits and later changes of its
    sizes.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`.
    to : matplotlib.axes.Axes, Table or matplotlib.transforms.Transform
        Coordinate system of the edges, as `xycoords` of
        `matplotlib.axes.Axes.annotate`. An Axes: data units of its x axis,
        converted by that axis, so numbers, dates and category names work. A
        Table: drawn positions of that table's columns, which must not follow `t`
        in turn. A Transform: numbers in its coordinates, e.g. ``fig.transFigure``
        for figure fractions or ``ax.transAxes``.
    edges : sequence, optional
        Column edges, one more than the number of data columns. With a Table as
        `to`, one drawn column position of that table per data column of `t`: the
        data column spans that column. If None, the edges come from `to`: on an
        axis of categories, each data column is centred on its category; on an
        axis of numbers or dates, on its bar (or group of bars) drawn along the
        axis, with the edges halfway between bar centres; on a Table, its data
        columns. A Transform needs `edges`.
    side : {"below", "above"}, optional
        Side of `to` the table sits on. An axes ends at its spine or, if further
        out, at the tick labels and label of its x axis; a table at its cells. If
        None, the table keeps its own vertical place. Not with a Transform as `to`.
    pad : float
        Space between `to` and the table on `side`, in points.

    Raises
    ------
    ValueError
        At the layout, if `edges` is None and the x axis has numbers or dates but
        no bars of one per data column, or a number of categories other than the
        number of data columns.

    See Also
    --------
    align_rows : Each data row centred on a value.
    align_below : Columns on the x axis of an axes, the table below it.

    Notes
    -----
    A later call of an ``align_*`` function on the same table replaces this one.
    Label columns sit to the left of the first data column. A column sized by
    ``t.artist.auto_set_column_width`` keeps the width of its texts. Empty columns
    (``empty_cols`` of `table`) get no width. Columns are not clipped: a column
    outside the limits is drawn outside the axes.
    """
    _align(t, to, edges, "x", side, pad)


def align_rows(
    t: Table,
    to: Axes | Table | Transform,
    centers: Sequence[Any] | None = None,
    *,
    side: str | None = None,
    pad: float = 4,
) -> None:
    """Centre each data row of a table on a value in a coordinate system.

    Each data row is aligned on its own: it is centred on its value, so it sits
    next to its bar or category, or beside a row of another table. The centres
    are values in `to`: the data of an axes (numbers, dates or categories), the
    drawn rows of another table, or a matplotlib transform, such as
    ``fig.transFigure``. Row heights and column widths are the table's own, in
    points (see `table`). The table is placed again at each layout: it follows
    figure resizing, changes of the limits and later changes of its sizes.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`.
    to : matplotlib.axes.Axes, Table or matplotlib.transforms.Transform
        Coordinate system of the centres, as `xycoords` of
        `matplotlib.axes.Axes.annotate`. An Axes: data units of its y axis,
        converted by that axis, so numbers, dates and category names work. A
        Table: drawn positions of that table's rows, which must not follow `t`
        in turn. A Transform: numbers in its coordinates, e.g. ``fig.transFigure``
        for figure fractions or ``ax.transAxes``.
    centers : sequence, optional
        Centre of each data row. With a Table as `to`, one drawn row position of
        that table per data row of `t`: the data row is centred on that row. If
        None, the centres come from `to`: on an axis of categories, the positions
        of the categories; on an axis of numbers or dates, the centres of the bars
        (or groups of bars) of ``ax.barh``; on a Table, its data rows. A Transform
        needs `centers`.
    side : {"left", "right"}, optional
        Side of `to` the table sits on. An axes ends at its spine or, if further
        out, at the tick labels and label of its y axis on that side; a table at
        its cells. If None, the table keeps its own horizontal place. Not with a
        Transform as `to`.
    pad : float
        Space between `to` and the table on `side`, in points.

    Raises
    ------
    ValueError
        At the layout, if `centers` is None and the y axis has numbers or dates
        but no bars of one per data row, or a number of categories other than the
        number of data rows.

    See Also
    --------
    align_columns : Each data column between two edges.
    align_beside : Rows on the y axis of an axes, the table beside it.

    Notes
    -----
    A later call of an ``align_*`` function on the same table replaces this one.
    Header rows sit above the topmost data row. Title and empty rows sit above the
    data row they stand before; rows after the last data row sit below it. Rows do
    not avoid each other: with centres closer than the row height, rows overlap.
    """
    _align(t, to, centers, "y", side, pad)


def _align(
    t: Table,
    to: Axes | Table | Transform,
    values: Sequence[Any] | None,
    axis: str,
    side: str | None,
    pad: float,
) -> None:
    name = "edges" if axis == "x" else "centers"
    if side is not None and side not in _SIDES[axis]:
        options = " or ".join(repr(s) for s in _SIDES[axis])
        msg = f"side must be {options}, not {side!r}"
        raise ValueError(msg)
    if isinstance(values, (Axes, Table, Transform)):
        msg = (
            f"{name} is a {type(values).__name__}: to and {name} look swapped; "
            f"give the target first, then the {name}"
        )
        raise TypeError(msg)
    if isinstance(to, Table):
        if to is t:
            raise ValueError("a table cannot be aligned to itself")
    elif isinstance(to, Transform):
        if values is None:
            msg = f"a Transform as to needs {name}"
            raise ValueError(msg)
        if side is not None:
            raise ValueError("side needs an axes or a table as to")
    elif not isinstance(to, Axes):
        msg = f"to must be an Axes, a Table or a Transform, not {to!r}"
        raise TypeError(msg)
    spec = t.spec
    n = len(spec.columns) if axis == "x" else len(spec.index)
    if axis == "y" and n == 0:
        raise ValueError("the table has no data row to align")
    along = _along(t, to, values, axis, n)

    def place(
        rows_px: list[float], cols_px: list[float]
    ) -> tuple[list[_Span] | None, list[_Span] | None]:
        rows: list[_Span] | None = None
        cols: list[_Span] | None = None
        if axis == "x":
            cols = _cols_on_spans(spec, along(), cols_px)
        else:
            rows = _rows_on_centers(spec, along(), rows_px)
        if side is None:
            return rows, cols
        edge = _box_edge(cast("Axes | Table", to), side)
        # at each layout, since savefig may change the dpi
        pad_px = pad * _backend.get_figure(t.artist).dpi / 72
        if side == "below":
            rows = _stack_down(edge - pad_px, rows_px)
        elif side == "above":
            rows = _stack_down(edge + pad_px + sum(rows_px), rows_px)
        elif side == "left":
            cols = _stack_right(edge - pad_px - sum(cols_px), cols_px)
        else:
            cols = _stack_right(edge + pad_px, cols_px)
        return rows, cols

    _attach(t, place)


def align_below(
    t: Table,
    ax: Axes,
    col_edges: Sequence[Any] | None = None,
    *,
    pad: float = 4,
) -> None:
    """Place a table below the x axis of an axes, with its columns on data values.

    Each data column spans two neighbouring column edges in data units of the x
    axis, so a column sits under its bar, month or category. Short for
    ``align_columns(t, ax, col_edges, side="below", pad=pad)``; see
    `align_columns`.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`. It may be drawn in `ax` or in another axes
        of the same figure.
    ax : matplotlib.axes.Axes
        Axes whose x axis the columns follow.
    col_edges : sequence, optional
        Column edges in data units of the x axis, one more than the number of data
        columns: numbers, dates or category names. If None, the edges come from the
        axis: on categories, each data column is centred on its category; on
        numbers or dates, on its bar (or group of bars) drawn in `ax`, with the
        edges halfway between bar centres. Without categories or bars, the layout
        raises a `ValueError`.
    pad : float
        Space between the x axis and the top of the table, in points. The x axis
        ends at the bottom spine or, if lower, at its tick labels and axis label.

    Notes
    -----
    The table sits below the tick labels and the label of the x axis, as they are
    at each draw; to put it right under the spine, hide them, e.g.
    ``ax.tick_params(labelbottom=False)``. Columns outside the x limits are drawn
    outside the axes, and ``tight_layout`` makes room for them.
    """
    align_columns(t, ax, col_edges, side="below", pad=pad)


def align_beside(
    t: Table,
    ax: Axes,
    row_centers: Sequence[Any] | None = None,
    *,
    side: str = "left",
    pad: float = 4,
) -> None:
    """Place a table beside the y axis of an axes, each body row next to its bar.

    Each data row is centred on its row centre in data units of the y axis, e.g.
    the bar positions of ``ax.barh``. Short for
    ``align_rows(t, ax, row_centers, side=side, pad=pad)``; see `align_rows`.

    Parameters
    ----------
    t : Table
        Table to place, made by `table`. It may be drawn in `ax` or in another axes
        of the same figure.
    ax : matplotlib.axes.Axes
        Axes whose y axis the rows follow.
    row_centers : sequence, optional
        Centre of each data row in data units of the y axis: numbers, dates or
        category names. If None, the centres come from the axis: the positions of
        its categories, or the centres of the bars (or groups of bars) of
        ``ax.barh``. Without categories or bars, the layout raises a `ValueError`.
    side : {"left", "right"}
        Side of the axes the table sits on.
    pad : float
        Space between the y axis and the table, in points. The y axis ends at the
        spine on `side` or, if further out, at its tick labels and axis label on
        that side.

    Notes
    -----
    Columns sit side by side from the axes edge outward. The table sits beyond the
    tick labels and the label of the y axis, as they are at each draw; to put it
    right next to the spine, hide them, e.g. ``ax.tick_params(labelleft=False)``.
    """
    if side not in _SIDES["y"]:
        msg = f"side must be 'left' or 'right', not {side!r}"
        raise ValueError(msg)
    align_rows(t, ax, row_centers, side=side, pad=pad)


def _along(
    t: Table, to: Axes | Table | Transform, values: Any, axis: str, n: int
) -> Callable[[], Any]:
    """Return a function that gives the data column spans or row centres in pixels."""
    if isinstance(to, Axes):
        return _along_axes(to, values, axis, n)
    if isinstance(to, Table):
        return _along_table(to, values, axis, n)
    floats = np.asarray(values, dtype=float)
    _check_count(floats, axis, n)

    def along() -> Any:
        if axis == "x":
            pts = np.column_stack([floats, floats * 0])
            return _edge_spans(to.transform(pts)[:, 0])
        pts = np.column_stack([floats * 0, floats])
        return to.transform(pts)[:, 1]

    return along


def _along_axes(ax: Axes, values: Any, axis: str, n: int) -> Callable[[], Any]:
    ax_axis = ax.xaxis if axis == "x" else ax.yaxis

    def along() -> Any:
        if values is None:
            centres, width = _default_centers(ax, axis, n)
            data = _edges_of(centres, width) if axis == "x" else centres
        else:
            data = np.asarray(ax_axis.convert_units(list(values)), dtype=float)
            _check_count(data, axis, n)
        if axis == "x":
            pts = np.column_stack([data, data * 0])
            return _edge_spans(ax.get_xaxis_transform().transform(pts)[:, 0])
        pts = np.column_stack([data * 0, data])
        return ax.get_yaxis_transform().transform(pts)[:, 1]

    return along


def _along_table(other: Table, values: Any, axis: str, n: int) -> Callable[[], Any]:
    tracks = other.spec.drawn_cols if axis == "x" else other.spec.drawn_rows
    if values is None:
        positions = [i for i, track in enumerate(tracks) if track.region is Region.BODY]
        if len(positions) != n:
            what = "columns" if axis == "x" else "rows"
            msg = (
                f"the other table has {len(positions)} data {what}, this one {n}: "
                f"give one drawn position of the other table per data {what[:-1]}"
            )
            raise ValueError(msg)
    else:
        positions = [int(v) for v in values]
        if len(positions) != n:
            what = "columns" if axis == "x" else "rows"
            msg = f"values holds {len(positions)} positions; the table has {n} {what}"
            raise ValueError(msg)

    def along() -> Any:
        # lay the other table out now, so its cells are not one frame late
        other.backend.layout(None)
        if axis == "x":
            return [_cell_px(other, 0, p)[0] for p in positions]
        return np.array([sum(_cell_px(other, p, 0)[1]) / 2 for p in positions])

    return along


def _cell_px(t: Table, row: int, col: int) -> tuple[_Span, _Span]:
    # ((x0, x1), (y0, y1)) of a drawn cell in pixels
    box = t.backend.bounds(row, col).transformed(t.backend.get_transform())
    return (box.x0, box.x1), (box.y0, box.y1)


def _check_count(values: np.ndarray, axis: str, n: int) -> None:
    if axis == "x" and len(values) != n + 1:
        msg = (
            f"the column edges hold {len(values)} edges; the table has {n} data "
            f"columns, so give {n + 1}"
        )
        raise ValueError(msg)
    if axis == "y" and len(values) != n:
        msg = f"the row centres hold {len(values)} centres; the table has {n} data rows"
        raise ValueError(msg)


def _default_centers(ax: Axes, axis: str, n: int) -> tuple[np.ndarray, float]:
    """Return the data centres of the columns (rows) from the axis, and a width."""
    ax_axis = ax.xaxis if axis == "x" else ax.yaxis
    what = "columns" if axis == "x" else "rows"
    give = (
        "give the column edges (col_edges, or edges of align_columns)"
        if axis == "x"
        else "give the row centres (row_centers, or centers of align_rows)"
    )
    # private matplotlib API (UnitData._mapping), guarded by a test
    mapping = getattr(ax_axis.units, "_mapping", None)
    if isinstance(ax_axis.get_converter(), StrCategoryConverter) and mapping:
        if len(mapping) != n:
            msg = (
                f"the {axis} axis holds {len(mapping)} categories; the table has "
                f"{n} data {what}: {give}"
            )
            raise ValueError(msg)
        return np.sort(np.fromiter(mapping.values(), dtype=float)), 1.0
    orientation = "vertical" if axis == "x" else "horizontal"
    groups = [
        c
        for c in ax.containers
        if isinstance(c, BarContainer) and c.orientation == orientation and len(c) == n
    ]
    if not groups:
        msg = (
            f"the {axis} axis holds no categories and no bars of one per data "
            f"{what[:-1]} ({n}), so the {what} have no default place: {give}"
        )
        raise ValueError(msg)
    if axis == "x":
        lows = np.array([[p.get_x() for p in g] for g in groups])
        sizes = np.array([[p.get_width() for p in g] for g in groups])
    else:
        lows = np.array([[p.get_y() for p in g] for g in groups])
        sizes = np.array([[p.get_height() for p in g] for g in groups])
    centres = (lows + sizes / 2).mean(axis=0)
    # the width of one group, for a table of one data column
    width = float(np.max(lows[:, 0] + sizes[:, 0]) - np.min(lows[:, 0]))
    return centres, width


def _edges_of(centres: np.ndarray, width: float) -> np.ndarray:
    # edges halfway between neighbouring centres, the outer ones as far out
    if len(centres) == 1:
        return np.array([centres[0] - width / 2, centres[0] + width / 2])
    mids = (centres[:-1] + centres[1:]) / 2
    first = 2 * centres[0] - mids[0]
    last = 2 * centres[-1] - mids[-1]
    return np.concatenate([[first], mids, [last]])


def _edge_spans(x_px: np.ndarray) -> list[_Span]:
    return [(float(a), float(b)) for a, b in zip(x_px[:-1], x_px[1:], strict=True)]


def _box_edge(to: Axes | Table, side: str) -> float:
    if isinstance(to, Axes):
        return _outer_edge(to, side)
    to.backend.layout(None)
    n_rows, n_cols = to.spec.shape
    xs = [_cell_px(to, 0, c)[0] for c in range(n_cols)]
    ys = [_cell_px(to, r, 0)[1] for r in range(n_rows)]
    if side == "below":
        return min(y0 for y0, _ in ys)
    if side == "above":
        return max(y1 for _, y1 in ys)
    if side == "left":
        return min(x0 for x0, _ in xs)
    return max(x1 for _, x1 in xs)


def _attach(
    t: Table,
    place: Callable[
        [list[float], list[float]], tuple[list[_Span] | None, list[_Span] | None]
    ],
) -> None:
    sizes = _sizes.of(t)
    running = False

    def hook() -> None:
        nonlocal running
        # a later align_* call on the same table replaces this one; a table that
        # follows this one in turn calls it back while it runs
        if getattr(t, "_alignment", None) is not hook or running:
            return
        if not sizes.rows_px:
            return  # the table's axes has no size yet
        running = True
        try:
            cols_px = list(sizes.cols_px)
            _refresh_auto_widths(t, cols_px)
            rows, cols = place(list(sizes.rows_px), cols_px)
            _set_cells(t, rows, cols)
            # this hook runs after the table's own layout update, so redo it
            t._update_layout()
        finally:
            running = False

    t._alignment = hook
    t.backend.on_layout(hook)
    t.artist.stale = True


def _outer_edge(ax: Axes, side: str) -> float:
    # the axes edge on `side`, moved out past the axis' tick labels and label
    if side in ("below", "above"):
        tight = ax.xaxis.get_tightbbox()
        if side == "below":
            edge = ax.bbox.y0
            return edge if tight is None else min(edge, tight.y0)
        edge = ax.bbox.y1
        return edge if tight is None else max(edge, tight.y1)
    tight = ax.yaxis.get_tightbbox()
    if side == "left":
        edge = ax.bbox.x0
        return edge if tight is None else min(edge, tight.x0)
    edge = ax.bbox.x1
    return edge if tight is None else max(edge, tight.x1)


def _celld(t: Table) -> dict[tuple[int, int], Cell]:
    # a table made by `table` is matplotlib's or blume's, which has the same cells
    table = cast("MplTable", t.artist)
    return table.get_celld()


def _refresh_auto_widths(t: Table, cols_px: list[float]) -> None:
    # matplotlib has just sized the columns of auto_set_column_width to their texts
    auto = getattr(t.artist, "_autoColumns", ())
    if not auto:
        return
    transform = t.backend.get_transform()
    origin = transform.transform((0.0, 0.0))
    for (row, col), cell in _celld(t).items():
        if col in auto and 0 <= col < len(cols_px) and row == 0:
            width = transform.transform((cell.get_width(), 0.0)) - origin
            cols_px[col] = width[0]


def _stack_down(top: float, heights: Sequence[float]) -> list[_Span]:
    # drawn rows from the top; each span is (bottom, top) in pixels
    spans = []
    for h in heights:
        spans.append((top - h, top))
        top -= h
    return spans


def _stack_right(left: float, widths: Sequence[float]) -> list[_Span]:
    spans = []
    for w in widths:
        spans.append((left, left + w))
        left += w
    return spans


def _cols_on_spans(
    spec, spans: Sequence[_Span], widths: Sequence[float]
) -> list[_Span]:
    # spans: (x0, x1) in pixels per data column
    tracks = spec.drawn_cols
    out: list[_Span] = [(0.0, 0.0)] * len(tracks)
    left = spans[0][0]
    labels = [i for i, t in enumerate(tracks) if t.region is Region.LABEL]
    for i in reversed(labels):
        out[i] = (left - widths[i], left)
        left -= widths[i]
    for i, track in enumerate(tracks):
        if track.region is Region.BODY:
            out[i] = spans[track.pos]
        elif track.region is Region.EMPTY:
            x = spans[track.pos][0] if track.pos < len(spans) else spans[-1][1]
            out[i] = (x, x)
    return out


def _rows_on_centers(spec, y_px: np.ndarray, heights: Sequence[float]) -> list[_Span]:
    tracks = spec.drawn_rows
    spans: list[_Span | None] = [None] * len(tracks)
    for i, track in enumerate(tracks):
        if track.region is Region.BODY:
            y, h = y_px[track.pos], heights[i]
            spans[i] = (y - h / 2, y + h / 2)
    body = [i for i, t in enumerate(tracks) if t.region is Region.BODY]
    # title and empty rows: stacked upward on the next body row, or downward
    # below the last one when no body row follows
    after: int | None = None
    for i in reversed(range(len(tracks))):
        if tracks[i].region is Region.BODY:
            after = i
        elif tracks[i].region is not Region.HEADER and after is not None:
            below = spans[i + 1]
            assert below is not None  # placed: a body row or a row placed on one
            spans[i] = (below[1], below[1] + heights[i])
    last = body[-1]
    for i in range(last + 1, len(tracks)):
        above = spans[i - 1]
        assert above is not None  # placed: the last body row or a row below it
        spans[i] = (above[0] - heights[i], above[0])
    # header rows: stacked upward on the highest row placed so far
    top = max(span[1] for span in spans if span is not None)
    for i in reversed(range(len(tracks))):
        if tracks[i].region is Region.HEADER:
            spans[i] = (top, top + heights[i])
            top += heights[i]
    # every drawn row is placed now: body rows, the rows next to them, header rows
    return cast("list[_Span]", spans)


def _set_cells(
    t: Table, rows: Sequence[_Span] | None, cols: Sequence[_Span] | None
) -> None:
    # None keeps the cells' own place in that direction
    to_table = t.backend.get_transform().inverted()
    for (row, col), cell in _celld(t).items():
        if rows is not None and not 0 <= row < len(rows):
            continue
        if cols is not None and not 0 <= col < len(cols):
            continue
        own_x, own_y = _cell_px(t, row, col)
        (x0, x1) = own_x if cols is None else cols[col]
        (y0, y1) = own_y if rows is None else rows[row]
        (tx0, ty0), (tx1, ty1) = to_table.transform([(x0, y0), (x1, y1)])
        cell.set_x(tx0)
        cell.set_y(ty0)
        cell.set_width(tx1 - tx0)
        cell.set_height(ty1 - ty0)
