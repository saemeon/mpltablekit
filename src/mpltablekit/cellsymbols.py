"""Cell symbols: ratings and status marks, written into the cell text by value.

Unlike the marks of `cellmarks`, which draw a layer at the cell edge, these
verbs set the cell text, so the symbols size the column and align with ``ha``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:
    from collections.abc import Iterator

    from .grid import Selection

__all__ = ["ratings", "status"]


def _body_cells(selection: Selection) -> Iterator[tuple[Selection, Any]]:
    """Yield each selected body cell with a value, and that value."""
    for cell in selection.iter_cells():
        if cell.keys()[0] is None:
            continue
        value = cell.value
        if value is None or (pd.api.types.is_scalar(value) and pd.isna(value)):
            continue
        yield cell, value


def _rating_text(x: float, scale: int, symbols: Sequence[str], sep: str) -> str:
    """Return the row of `scale` symbols for `x` filled symbols."""
    steps = len(symbols) - 1
    # nearest step, halves up; the small term absorbs float error such as 0.1 * 3
    filled = math.floor(min(max(x, 0.0), scale) * steps + 0.5 + 1e-9) / steps
    glyphs = [
        symbols[round(min(max(filled - i, 0.0), 1.0) * steps)] for i in range(scale)
    ]
    text = sep.join(glyphs)
    return text


def ratings(
    selection: Selection,
    *,
    scale: int = 5,
    symbols: Sequence[str] = "☆★",
    vmin: float = 0,
    vmax: float | None = None,
    sep: str = "",
    **props: Any,
) -> Selection:
    """Show each cell's value as a row of rating symbols, e.g. ★★★☆☆.

    Natural mode: per cell; each cell's text becomes its rating, no ``per=``.

    The value is scaled from `vmin` to `vmax` onto 0 to `scale` filled symbols
    and rounded to the nearest step (halves up). Each symbol is empty, full or,
    with more than two `symbols`, partly filled. The rating replaces the cell
    text, so the column takes the width of the symbols; values outside `vmin`
    to `vmax` show as all empty or all full.

    Parameters
    ----------
    selection : Selection
        Cells to rate. Cells without a numeric value (missing, text, header or
        label cells) keep their text.
    scale : int
        Number of symbols in each rating.
    symbols : sequence of str
        Symbols from empty to full. Two symbols give whole steps (``"☆★"``),
        three give half steps (``"○◐●"``), more give finer steps. The font must
        have the glyphs: a missing glyph draws as an empty box, with only a
        warning at draw time. matplotlib's default font (DejaVu Sans) has
        ``★☆○◔◐◑◕●`` but no half star (e.g. ``"⯪"``).
    vmin, vmax : float
        Values shown as no and as `scale` filled symbols. If `vmax` is None,
        `scale`, so the value counts filled symbols. With ``scale=1``, `vmin`
        and `vmax` map each value onto one symbol, e.g. levels 1 to 3 onto
        ``"○◐●"``.
    sep : str
        Text between two symbols.
    **props
        Text properties of each rated cell, as `Selection.set`.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The ratings are the cells' texts (see
        `Selection.texts`); no layer is added.

    Raises
    ------
    ValueError
        If `scale` is less than 1, `symbols` has fewer than two items, or
        `vmax` is not greater than `vmin`.

    Examples
    --------
    >>> t.loc[:, ["Stars"]].ratings()
    >>> t.loc[:, ["Score"]].ratings(scale=5, symbols="○◐●", vmax=10)
    >>> t.loc[:, ["Level"]].ratings(scale=1, symbols="○◐●", vmin=1, vmax=3)
    """
    if scale < 1:
        raise ValueError(f"scale {scale}: give at least 1 symbol")
    if len(symbols) < 2:
        raise ValueError("give at least two symbols: empty and full")
    high = float(scale) if vmax is None else float(vmax)
    if high <= vmin:
        raise ValueError(f"vmax {high} must be greater than vmin {vmin}")
    for cell, value in _body_cells(selection):
        number = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
        if pd.isna(number):
            continue
        x = (float(number) - vmin) / (high - vmin) * scale
        cell.set(text=_rating_text(x, scale, symbols, sep), **props)
    return selection


def status(
    selection: Selection,
    mapping: Mapping[Any, str | tuple[str, Any]],
    *,
    word: bool = True,
    sep: str = "  ",
    **props: Any,
) -> Selection:
    """Mark each cell by its category: a symbol before its word, in a colour.

    Natural mode: per cell; each cell with a mapped value gets its mark, no
    ``per=``.

    Colour should never be the only signal: each category gets its own symbol,
    and by default the word stays, so the colour only repeats both. Symbol,
    word and colour form the cell text, so the column takes their width. The
    word is the shown text (after ``formats``); calling the verb twice adds the
    symbol twice.

    Parameters
    ----------
    selection : Selection
        Cells to mark. A cell whose data value is not a key of `mapping`, and
        header and label cells, keep their text.
    mapping : dict
        Mark of each category, by the cell's data value: a symbol, or a pair
        (symbol, colour). A colour of None keeps the text colour. The font
        must have the symbol; matplotlib's default font has e.g. ``✓●▲■◆✗``.
    word : bool
        If True, the text is the symbol, `sep` and the word; if False, the
        symbol replaces the word.
    sep : str
        Text between the symbol and the word.
    **props
        Text properties of each marked cell, as `Selection.set`.

    Returns
    -------
    Selection
        `selection`, so verbs chain. The marks are the cells' texts and colours
        (see `Selection.texts`); no layer is added.

    Examples
    --------
    >>> t.loc[:, ["Status"]].status(
    ...     {"Done": "✓", "At risk": ("▲", "#4a7ab5"), "Late": ("■", "#c0504d")}
    ... )
    """
    for cell, value in _body_cells(selection):
        try:
            mark = mapping.get(value)
        except TypeError:  # an unhashable value is no category
            continue
        if mark is None:
            continue
        symbol, color = (mark, None) if isinstance(mark, str) else mark
        text = f"{symbol}{sep}{cell.text}" if word else symbol
        style = props if color is None else {**props, "color": color}
        cell.set(text=text, **style)
    return selection
