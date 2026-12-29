"""Charts in cells: plain matplotlib axes over table cells, and plot functions.

`add_axes` puts one axes over a selection; `plot_column` puts one axes over each
body cell of a column and calls a plot function such as `cell_bar` or `cell_sparkline`.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from matplotlib.patches import Wedge

from .layers import AxesLayer

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from ._table import Table
    from .grid import Selection
    from .layers import Pad

__all__ = [
    "add_axes",
    "cell_bar",
    "cell_bullet",
    "cell_donut",
    "cell_dot",
    "cell_dumbbell",
    "cell_hist",
    "cell_interval",
    "cell_range",
    "cell_sparkline",
    "cell_winloss",
    "plot_column",
]


def add_axes(
    selection: Selection, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any
) -> Axes:
    """Add an axes over the box of a selection.

    Natural mode: per group; one axes over the box of the whole selection, no ``per=``.

    The axes follows the cells when the table is laid out again or the figure is
    resized. It is a plain matplotlib axes with a transparent face and, by
    default, without axis lines, ticks or grid.

    Parameters
    ----------
    selection : Selection
        Cells to cover: one cell or a span of cells; with gaps, their box
        covers the gaps too.
    pad : float or (float, float)
        Space added on each side of the cells, in points; a pair gives the
        horizontal and the vertical pad. Negative values shrink.
    axis_off : bool
        If True, the axes has no axis lines, ticks, tick labels or grid, as
        ``Axes.set_axis_off``. If False, a normal axes, styled by rcParams.
    **kwargs
        Forwarded to ``Axes.inset_axes``, e.g. ``sharex`` or ``facecolor``.

    Returns
    -------
    matplotlib.axes.Axes
        The new axes.
    """
    layer = AxesLayer(selection, pad=pad, **kwargs)
    layer.set_label("add_axes")
    ax = layer.ax
    if axis_off:
        ax.set_axis_off()
    return ax


def plot_column(
    table: Table,
    col: Hashable,
    fn: Callable[..., Any],
    *,
    sharex: bool = True,
    sharey: bool = True,
    pad: Pad = 0,
    keep_text: bool = False,
    **kwargs: Any,
) -> list[Axes]:
    """Draw a chart in each body cell of a column.

    Natural mode: per cell; one chart in each body cell, no ``per=``.

    Calls ``fn(ax, value, **kwargs)`` with a new axes over each body cell of the
    column and the cell's data value. Cells with a missing value get no axes.

    Parameters
    ----------
    table : Table
        Table to draw in.
    col : object
        Data column label, as in ``t.loc[:, col]``.
    fn : callable
        Plot function ``fn(ax, value, **kwargs)``, e.g. `cell_bar` or
        `cell_sparkline`.
    sharex, sharey : bool
        If True, all axes of the column share the x (y) scale, so the charts can be
        compared across rows.
    pad : float or (float, float)
        Space added on each side of each cell, in points; negative values shrink.
    keep_text : bool
        If False, the texts of the covered cells are blanked.
    **kwargs
        Forwarded to `fn`.

    Returns
    -------
    list of matplotlib.axes.Axes
        One axes per cell with a value, from the top row down.
    """
    column = table.loc[:, col]
    axes: list[Axes] = []
    for position, value in zip(column.positions, column.values, strict=True):
        if _is_missing(value):
            continue
        first = axes[0] if axes else None
        cell = replace(column, positions=(position,))
        ax = add_axes(
            cell,
            pad=pad,
            sharex=first if sharex else None,
            sharey=first if sharey else None,
        )
        fn(ax, value, **kwargs)
        if not keep_text:
            # blank, not hide: matplotlib's auto font size still measures hidden text
            table.backend.cell(*position).get_text().set_text("")
        axes.append(ax)
    return axes


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        # a sequence (a sparkline's values) is not missing
        return False


# Plot functions: fn(ax, value, **kwargs), each a plain matplotlib chart.


def cell_bar(
    ax: Axes, value: float, *, height: float = 0.6, color: Any = None, **kwargs: Any
) -> None:
    """Draw a horizontal bar from zero to a value.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : float
        Length of the bar, in data units; negative values go left.
    height : float
        Height of the bar, as a fraction of the axes height.
    color : color or None
        Bar colour. If None, the first colour of the property cycle.
    **kwargs
        Forwarded to ``Axes.barh``.
    """
    ax.barh(0, value, height=height, color=color or "C0", **kwargs)
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_sparkline(
    ax: Axes,
    values: Sequence[float],
    *,
    color: Any = None,
    end_dot: bool = True,
    **kwargs: Any,
) -> None:
    """Draw a line through a sequence of values, without axes.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    values : sequence of float
        Values at x = 0, 1, 2, ...
    color : color or None
        Line colour. If None, the first colour of the property cycle.
    end_dot : bool
        If True, a dot marks the last value.
    **kwargs
        Forwarded to ``Axes.plot``.
    """
    ys = np.asarray(values, dtype=float)
    xs = np.arange(len(ys))
    color = color or "C0"
    kwargs.setdefault("linewidth", 1)
    ax.plot(xs, ys, color=color, **kwargs)
    if end_dot and len(ys):
        ax.plot(xs[-1:], ys[-1:], "o", color=color, markersize=2.5)
    ax.set_axis_off()


def cell_dot(ax: Axes, value: float, *, color: Any = None, **kwargs: Any) -> None:
    """Draw a dot at a value on a horizontal scale.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : float
        Position of the dot, in data units.
    color : color or None
        Dot colour. If None, the first colour of the property cycle.
    **kwargs
        Forwarded to ``Axes.plot``.
    """
    kwargs.setdefault("markersize", 5)
    ax.plot([value], [0], "o", color=color or "C0", **kwargs)
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_range(
    ax: Axes,
    value: Sequence[float],
    *,
    color: Any = None,
    marker: str = "o",
    linewidth: float = 2,
    **kwargs: Any,
) -> None:
    """Draw a line from a low to a high value, with a marker at a third value.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : (float, float) or (float, float, float)
        Low and high end of the line, and optionally the value to mark, in data
        units.
    color : color or None
        Line and marker colour. If None, the first colour of the property cycle.
    marker : str
        Marker of the third value, as in ``Axes.plot``.
    linewidth : float
        Width of the line, in points.
    **kwargs
        Forwarded to ``Axes.plot`` of the marker.
    """
    if len(value) not in (2, 3):
        msg = f"value {value!r}: give (low, high) or (low, high, mark)"
        raise ValueError(msg)
    low, high = value[0], value[1]
    color = color or "C0"
    ax.plot(
        [low, high], [0, 0], color=color, linewidth=linewidth, solid_capstyle="round"
    )
    if len(value) == 3:
        kwargs.setdefault("markersize", 5)
        ax.plot([value[2]], [0], marker, color=color, **kwargs)
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_winloss(
    ax: Axes,
    values: Sequence[float],
    *,
    color: Any = None,
    loss_color: Any = None,
    width: float = 0.7,
    **kwargs: Any,
) -> None:
    """Draw a win/loss strip: one bar up per win, one bar down per loss.

    Only the sign of each value counts, so +1/-1/0 and score differences work
    alike. A zero (a draw) gets no bar.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    values : sequence of float
        Results at x = 0, 1, 2, ...; positive is a win, negative a loss.
    color : color or None
        Colour of the wins. If None, the first colour of the property cycle.
    loss_color : color or None
        Colour of the losses. If None, the fourth colour of the property cycle.
    width : float
        Width of each bar, as a fraction of the space per value.
    **kwargs
        Forwarded to ``Axes.bar``.
    """
    signs = np.sign(np.asarray(values, dtype=float))
    xs = np.arange(len(signs))
    played = signs != 0
    colors = np.where(signs[played] > 0, 0, 1)
    palette = [color or "C0", loss_color or "C3"]
    ax.bar(
        xs[played],
        signs[played],
        width=width,
        color=[palette[c] for c in colors],
        **kwargs,
    )
    ax.set_xlim(-0.5, len(signs) - 0.5)
    ax.set_ylim(-1.2, 1.2)
    ax.set_axis_off()


def cell_bullet(
    ax: Axes,
    value: float | Sequence[float],
    *,
    target: float | None = None,
    ranges: Sequence[float] | None = None,
    color: Any = None,
    target_color: Any = "0.15",
    range_colors: Sequence[Any] | None = None,
    height: float = 0.35,
    **kwargs: Any,
) -> None:
    """Draw a bullet chart: a value bar, a target mark and optional ranges.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : float or (float, float)
        Length of the bar from zero, in data units; a pair gives the value and
        the target of this cell.
    target : float or None
        Position of the target mark, in data units, for a `value` without its
        own target. If None and `value` has no target, no mark.
    ranges : sequence of float or None
        Upper ends of the background ranges, from zero, in increasing order,
        e.g. ``(50, 80, 100)`` for poor, fair and good. If None, no ranges.
    color : color or None
        Bar colour. If None, the first colour of the property cycle.
    target_color : color
        Colour of the target mark.
    range_colors : sequence of color or None
        One colour per range, from the lowest. If None, greys from dark to light.
    height : float
        Height of the bar, as a fraction of the axes height. The ranges fill
        the axes height and the target mark is twice the bar height.
    **kwargs
        Forwarded to ``Axes.barh`` of the value bar.
    """
    given = np.atleast_1d(np.asarray(value, dtype=float))
    if given.size == 1:
        measure, own_target = float(given[0]), target
    elif given.size == 2:
        measure, own_target = float(given[0]), float(given[1])
    else:
        msg = f"value {value!r}: give a number or (value, target)"
        raise ValueError(msg)
    if ranges is not None:
        ends = np.asarray(ranges, dtype=float)
        if range_colors is None:
            range_colors = [str(g) for g in np.linspace(0.72, 0.92, len(ends))]
        starts = np.concatenate([[0.0], ends[:-1]])
        ax.barh(0, ends - starts, left=starts, height=1, color=list(range_colors))
    ax.barh(0, measure, height=height, color=color or "C0", **kwargs)
    if own_target is not None:
        ax.plot(
            [own_target, own_target],
            [-height, height],
            color=target_color,
            linewidth=1.5,
            solid_capstyle="butt",
        )
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_interval(
    ax: Axes,
    value: Sequence[float],
    *,
    reference: float | None = 0,
    color: Any = None,
    marker: str = "o",
    linewidth: float = 1.2,
    capsize: float = 2,
    **kwargs: Any,
) -> None:
    """Draw an estimate with its confidence interval, as in a forest plot.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : (float, float, float)
        Low end, high end and estimate, in data units, in the order of
        `cell_range`.
    reference : float or None
        Position of a thin vertical line, e.g. 0 for no effect or 1 for a ratio.
        In the cells of a column the lines join. If None, no line.
    color : color or None
        Colour of the interval and the marker. If None, the first colour of the
        property cycle.
    marker : str
        Marker of the estimate, as in ``Axes.plot``.
    linewidth : float
        Width of the interval line, in points.
    capsize : float
        Half the height of the caps at the ends, in points.
    **kwargs
        Forwarded to ``Axes.errorbar``.
    """
    if len(value) != 3:
        raise ValueError(f"value {value!r}: give (low, high, estimate)")
    low, high, estimate = (float(v) for v in value)
    if not low <= estimate <= high:
        raise ValueError(f"value {value!r}: the estimate lies outside (low, high)")
    if reference is not None:
        ax.axvline(reference, color="0.6", linewidth=0.8, zorder=1)
    kwargs.setdefault("markersize", 4)
    ax.errorbar(
        [estimate],
        [0],
        xerr=[[estimate - low], [high - estimate]],
        fmt=marker,
        color=color or "C0",
        elinewidth=linewidth,
        capthick=linewidth,
        capsize=capsize,
        **kwargs,
    )
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_dumbbell(
    ax: Axes,
    value: Sequence[float],
    *,
    colors: tuple[Any, Any] | None = None,
    line_color: Any = "0.75",
    linewidth: float = 2,
    **kwargs: Any,
) -> None:
    """Draw two dots joined by a line, e.g. a value before and after.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : (float, float)
        Positions of the first and the second dot, in data units.
    colors : (color, color) or None
        Colours of the first and the second dot. If None, grey and the first
        colour of the property cycle.
    line_color : color
        Colour of the line.
    linewidth : float
        Width of the line, in points.
    **kwargs
        Forwarded to ``Axes.plot`` of the dots.
    """
    if len(value) != 2:
        raise ValueError(f"value {value!r}: give (first, second)")
    first, second = colors or ("0.5", "C0")
    ax.plot(list(value), [0, 0], color=line_color, linewidth=linewidth, zorder=1)
    kwargs.setdefault("markersize", 5)
    for position, color in zip(value, (first, second), strict=True):
        ax.plot([position], [0], "o", color=color, **kwargs)
    ax.set_ylim(-0.5, 0.5)
    ax.set_axis_off()


def cell_hist(
    ax: Axes,
    values: Sequence[float],
    *,
    bins: Any = 10,
    color: Any = None,
    **kwargs: Any,
) -> None:
    """Draw a histogram of a sequence of values, without axes.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    values : sequence of float
        Values to count. Missing values are left out.
    bins : int or sequence of float
        Number of bins, or their edges, as in ``Axes.hist``. Give the edges, or a
        ``range``, for the same bins in every cell.
    color : color or None
        Bar colour. If None, the first colour of the property cycle.
    **kwargs
        Forwarded to ``Axes.hist``, e.g. ``density=True``.
    """
    data = np.asarray(values, dtype=float)
    ax.hist(data[~np.isnan(data)], bins=bins, color=color or "C0", **kwargs)
    ax.set_axis_off()


def cell_donut(
    ax: Axes,
    value: float,
    *,
    total: float = 1,
    color: Any = None,
    rest_color: Any = "0.88",
    width: float = 0.35,
    **kwargs: Any,
) -> None:
    """Draw a share as a part of a ring, clockwise from the top.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw in.
    value : float
        The share, from 0 to `total`.
    total : float
        Value of the full ring, e.g. 100 for percentages.
    color : color or None
        Colour of the share. If None, the first colour of the property cycle.
    rest_color : color
        Colour of the rest of the ring.
    width : float
        Width of the ring, as a fraction of its radius; 1 gives a pie.
    **kwargs
        Properties of both parts, as ``Patch.set``.
    """
    if not 0 <= value <= total:
        raise ValueError(f"value {value!r}: give a share from 0 to total={total!r}")
    end = 90 - 360 * value / total
    kwargs = {"linewidth": 0, **kwargs}
    for start, stop, fill in ((-270, end, rest_color), (end, 90, color or "C0")):
        if stop > start:
            ring = Wedge((0, 0), 1, start, stop, width=width, facecolor=fill, **kwargs)
            ax.add_patch(ring)
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.set_axis_off()
