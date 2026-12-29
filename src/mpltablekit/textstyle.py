"""Text verbs: `bold`, `italic` and `color`, and the alignment on decimal marks.

The first three are shortcuts for one property of `Selection.set` each; each takes
a value, a mapping of cell values or a function of the cell value.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from matplotlib import rcParams
from matplotlib.colors import to_rgba

from ._backend import TABLE_ZORDER
from .layers import LayerGroup, PatchLayer

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["align_decimals", "bold", "color", "italic"]

Choice = bool | Mapping[Hashable, Any] | Callable[[Any], Any] | None


def _lookup(mapping: Mapping[Hashable, Any]) -> Callable[[Any], Any]:
    """Return a function that maps a cell value, or None for a missing key."""

    def get(value: Any) -> Any:
        try:
            return mapping.get(value)
        except TypeError:  # an unhashable value is no key
            return None

    return get


def _set(
    selection: Selection,
    key: str,
    value: Any,
    convert: Callable[[Any], Any],
    na_action: Literal["ignore"] | None,
    pass_cell: bool,
) -> Selection:
    """Set one property to a value, or to a function of the cell or its value."""
    if isinstance(value, Mapping):
        # the keys of a mapping are values, never cells
        value, pass_cell = _lookup(value), False
    if callable(value):
        func = value

        def converted(v: Any) -> Any:
            return convert(func(v))

        props: dict[str, Any] = {key: converted}
        return selection.set(na_action=na_action, pass_cell=pass_cell, **props)
    fixed = convert(value)
    if fixed is None:
        return selection
    props = {key: fixed}
    return selection.set(na_action=na_action, **props)


def _switch(name: str, on: str, off: str) -> Callable[[Any], Any]:
    """Return a converter from True, False or None to a font property value."""

    def convert(value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, (bool, np.bool_)):
            return on if value else off
        msg = f"{name}() takes True, False or None per cell, not {value!r}"
        raise TypeError(msg)

    return convert


def bold(
    selection: Selection,
    value: Choice = True,
    *,
    na_action: Literal["ignore"] | None = None,
    pass_cell: bool = False,
) -> Selection:
    """Set the text of the selected cells bold, as ``set(fontweight="bold")``.

    Natural mode: per cell, as `Selection.set`, so there is no ``per=``.
    True sets ``fontweight="bold"``, False sets ``"normal"`` (to undo) and None
    leaves the cell unchanged. A mapping or a function gets each cell's value
    (see `Selection.values`) and gives True, False or None; a value that is no
    key of the mapping leaves the cell unchanged. A function gets missing values
    (NaN, None) too, unless ``na_action="ignore"``.

    Parameters
    ----------
    selection : Selection
        Cells to set.
    value : bool, mapping or callable
        True, False or None for all cells; a mapping from cell value to one of
        these; or a function of the cell value that returns one of these.
    na_action : {None, "ignore"}
        If "ignore", the cells without a value (NaN, None) stay unchanged, as in
        `Selection.set`.
    pass_cell : bool
        If True, a function gets the cell as a `Selection` of one cell instead
        of its value, as in `Selection.set`. A mapping is always looked up by the
        value.

    Returns
    -------
    Selection
        The selection itself, so calls chain.

    Raises
    ------
    TypeError
        If a value for a cell is not True, False or None.

    Examples
    --------
    >>> t.rows[["Total"]].bold()
    >>> t.loc[:, "Change"].bold(lambda v: v < -5)
    >>> t.header[0, :].bold(False)
    """
    convert = _switch("bold", "bold", "normal")
    return _set(selection, "fontweight", value, convert, na_action, pass_cell)


def italic(
    selection: Selection,
    value: Choice = True,
    *,
    na_action: Literal["ignore"] | None = None,
    pass_cell: bool = False,
) -> Selection:
    """Set the text of the selected cells italic, as ``set(fontstyle="italic")``.

    Natural mode: per cell, as `Selection.set`, so there is no ``per=``.
    True sets ``fontstyle="italic"``, False sets ``"normal"`` (to undo) and None
    leaves the cell unchanged. A mapping or a function gets each cell's value
    (see `Selection.values`) and gives True, False or None; a value that is no
    key of the mapping leaves the cell unchanged. A function gets missing values
    (NaN, None) too, unless ``na_action="ignore"``.

    Parameters
    ----------
    selection : Selection
        Cells to set.
    value : bool, mapping or callable
        True, False or None for all cells; a mapping from cell value to one of
        these; or a function of the cell value that returns one of these.
    na_action : {None, "ignore"}
        If "ignore", the cells without a value (NaN, None) stay unchanged, as in
        `Selection.set`.
    pass_cell : bool
        If True, a function gets the cell as a `Selection` of one cell instead
        of its value, as in `Selection.set`. A mapping is always looked up by the
        value.

    Returns
    -------
    Selection
        The selection itself, so calls chain.

    Raises
    ------
    TypeError
        If a value for a cell is not True, False or None.

    Examples
    --------
    >>> t.loc[:, "Note"].italic()
    >>> t.loc[:, "Source"].italic({"estimate": True})
    """
    convert = _switch("italic", "italic", "normal")
    return _set(selection, "fontstyle", value, convert, na_action, pass_cell)


def color(
    selection: Selection,
    value: Any,
    *,
    na_action: Literal["ignore"] | None = None,
    pass_cell: bool = False,
) -> Selection:
    """Set the text colour of the selected cells, as ``set(color=value)``.

    Natural mode: per cell, as `Selection.set`, so there is no ``per=``.
    A mapping or a function gets each cell's value (see `Selection.values`) and
    gives a colour; None, or a value that is no key of the mapping, leaves the
    cell unchanged. A function gets missing values (NaN, None) too, unless
    ``na_action="ignore"``. A mapping works only in these shortcuts, not in
    ``set``, where some properties take a dict.

    ``"auto"`` makes each text readable on its fill: white or the text colour of
    ``rcParams["text.color"]`` (black instead of white if that one is light),
    whichever has the higher contrast.

    Parameters
    ----------
    selection : Selection
        Cells to set.
    value : color, mapping or callable
        A matplotlib colour for all cells; a mapping from cell value to colour;
        or a function of the cell value that returns a colour or None. ``"auto"``
        chooses a light or a dark colour by the fill in the middle of each cell:
        its ``facecolor`` and the filled layers below its text (`heat`, `shade`,
        ``highlight_*``) as they are at the call, so fill the cells first.
    na_action : {None, "ignore"}
        If "ignore", the cells without a value (NaN, None) stay unchanged, as in
        `Selection.set`.
    pass_cell : bool
        If True, a function gets the cell as a `Selection` of one cell instead
        of its value, as in `Selection.set`. A mapping is always looked up by the
        value.

    Returns
    -------
    Selection
        The selection itself, so calls chain.

    Examples
    --------
    >>> t.loc[:, "Status"].color({"Late": "red", "Done": "grey"})
    >>> t.loc[:, "Change"].color(lambda v: "red" if v < 0 else None)
    >>> t.loc["Oslo", :].color("red", na_action="ignore")
    >>> t.body.heat("Blues").color("auto")
    """
    if isinstance(value, str) and value == "auto":
        # cell by cell: a function given to `set` skips the labels beside body cells
        colors = _readable_colors(selection)
        for cell in selection.split("cell"):
            cell.set(color=colors[cell.positions[0]], na_action=na_action)
        return selection
    return _set(selection, "color", value, lambda c: c, na_action, pass_cell)


def _readable_colors(selection: Selection) -> dict[tuple[int, int], Any]:
    """Return for each cell the text colour that contrasts most with its fill."""
    own = rcParams["text.color"]
    other = "white" if _luminance(to_rgba(own)) < 0.5 else "black"
    colors = {}
    for position, fill in _fills(selection).items():
        contrast = {c: _contrast(to_rgba(c), fill) for c in (own, other)}
        # own first: it wins a tie
        colors[position] = max(contrast, key=lambda c: contrast[c])
    return colors


def _fills(selection: Selection) -> dict[tuple[int, int], tuple[float, ...]]:
    """Return the colour behind the text of each cell, in the middle of the cell."""
    # places the cells, so that the patches can be asked for a point
    selection.get_window_extent()
    table, ax = selection.get_table(), selection.get_axes()
    shown = ax.axison and ax.patch.get_visible()
    page = to_rgba(selection.get_figure().get_facecolor())
    ground = _over(to_rgba(ax.get_facecolor()), page) if shown else page
    patches: dict[tuple[int, int], list[Any]] = {}
    for layer in _leaves(table.layers):
        if isinstance(layer, PatchLayer):
            for position in layer.selection.positions:
                patches.setdefault(position, []).extend(layer.artists)
    fills = {}
    for cell in selection.iter_cells():
        position = cell.positions[0]
        drawn = table.backend.cell(*position)
        # plottable's cells keep their patch as an attribute
        below = [getattr(drawn, "rectangle_patch", drawn)]
        middle = cell.transform.transform((0.5, 0.5))
        below += [
            patch
            for patch in sorted(patches.get(position, []), key=lambda p: p.get_zorder())
            if patch.get_zorder() <= TABLE_ZORDER and patch.contains_point(middle)
        ]
        fill = ground
        for patch in below:
            if patch.get_visible() and patch.get_fill():
                fill = _over(to_rgba(patch.get_facecolor()), fill)
        fills[position] = fill
    return fills


def _leaves(group: LayerGroup) -> list[Any]:
    """Return the layers of a group and of the groups in it, in the order added."""
    found: list[Any] = []
    for layer in group:
        found += _leaves(layer) if isinstance(layer, LayerGroup) else [layer]
    return found


def _over(top: tuple[float, ...], below: tuple[float, ...]) -> tuple[float, ...]:
    """Return the opaque colour of `top` drawn over `below`."""
    alpha = top[3]
    mixed = [alpha * a + (1 - alpha) * b for a, b in zip(top, below, strict=True)]
    return (*mixed[:3], 1.0)


def _luminance(rgba: tuple[float, ...]) -> float:
    """Return the relative luminance of a colour, 0 to 1, as WCAG defines it."""
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgba[:3]
    ]
    red, green, blue = linear
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Return the contrast ratio of two colours, 1 to 21, as WCAG defines it."""
    low, high = sorted((_luminance(a), _luminance(b)))
    return (high + 0.05) / (low + 0.05)


def align_decimals(selection: Selection, *, decimal: str = ".") -> Selection:
    """Line up the numbers of each column on their decimal marks.

    Natural mode: per column of the selection, so there is no ``per=``. The texts
    are right-aligned and each moves left until its decimal mark sits under the
    others, so text after a number (stars, a percent sign, a closing
    parenthesis) does not move the digits. The longest text after a mark ends at
    the padding of the cell. The place is measured at each draw, in the font of
    each text; a column without a set width grows to fit.

    Parameters
    ----------
    selection : Selection
        Cells to align. A text without a decimal mark ends its first number at
        the mark (``"12"`` ends where the ``12`` of ``"12.5"`` ends), and a text
        without a digit (a dash) ends there too. A text of several lines, or one
        with the mark inside mathtext, is right-aligned only.
    decimal : str
        Decimal mark of the texts, as in `fmt_number`.

    Returns
    -------
    Selection
        The selection itself, so calls chain. Set another ``ha`` later to end
        the alignment of a cell; a second call aligns its cells anew.

    Raises
    ------
    NotImplementedError
        On a plottable table, which places its own cells.

    Examples
    --------
    >>> t.loc[:, ["Estimate", "Share"]].align_decimals()
    >>> t.loc[["Mean", "Std"], :].align_decimals(decimal=",")
    """
    selection.get_table()._align_decimals(selection, decimal)
    selection.set(ha="right")
    return selection
