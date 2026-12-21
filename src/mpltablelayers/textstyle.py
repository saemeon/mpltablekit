"""Short text verbs: shortcuts for one property of `Selection.set` each.

Each takes a value, a mapping of cell values or a function of the cell value.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Mapping
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

if TYPE_CHECKING:
    from .grid import Selection

__all__ = ["bold", "color", "italic"]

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

    Parameters
    ----------
    selection : Selection
        Cells to set.
    value : color, mapping or callable
        A matplotlib colour for all cells; a mapping from cell value to colour;
        or a function of the cell value that returns a colour or None.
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
    """
    return _set(selection, "color", value, lambda c: c, na_action, pass_cell)
