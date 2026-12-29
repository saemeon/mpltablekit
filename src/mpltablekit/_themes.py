"""Themes: named bundles of defaults that `table` applies while it builds a table."""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from . import _sizes, formatters
from ._select.headers import HeaderStyle, booktabs
from ._select.rows import RowStyle
from ._select.spec import Region

if TYPE_CHECKING:
    from ._styles import Parts
    from ._table import Table

#: Most decimals a theme gives a float column.
MAX_DECIMALS = 2

#: Significant digits of a float column whose values are not exact at MAX_DECIMALS.
SIGNIFICANT = 3

#: An integer column with all values in this range holds years: no separator.
YEARS = (1900, 2100)


@dataclass(frozen=True)
class Theme:
    """Defaults that `table` applies while it draws a table.

    An argument passed to `table` wins over the field of the same name. Make a
    variant of a theme with ``dataclasses.replace(mtk.report_theme, ...)``.

    Parameters
    ----------
    header : HeaderStyle, optional
        Header style, e.g. `booktabs`.
    rows : RowStyle, optional
        Row label style, e.g. `title_rows`.
    na_rep : str, optional
        Text of a missing value.
    fontsize : float, optional
        Font size in points. If None, the back end sizes the font to fit.
    format_numbers : bool
        If True, number columns get `fmt_number`: integers with 0 decimals, and
        without a thousands separator if all are years from 1900 to 2100; floats
        with the fewest decimals, at most 2, that show every value, else 3
        significant digits of the median.
    align_by_type : bool
        If True, numbers align right and other values left, in the body, in the
        header cells over one column and in the label columns.
    index_names : bool
        If True, the index names are written in the corner cells.
    style : callable, optional
        Function ``style(t)`` called with the drawn `Table`, for all that the
        other fields do not cover: `Selection.set`, verbs and layers. It runs
        after the other fields and does not count as styling, so rows can still
        be inserted; each insert draws the grid again, removes the layers of
        `style` and calls it again. It must not insert rows or place the table
        (`align_*`). Leave titles, notes and sources to the caller.

    Examples
    --------
    >>> def style(t):
    ...     t.header[:].set(facecolor="#1a5276", color="white")
    >>> theme = dataclasses.replace(mtk.report_theme, style=style)
    >>> t = mtk.table(df, theme=theme)
    """

    header: HeaderStyle | None = None
    rows: RowStyle | None = None
    na_rep: str | None = None
    fontsize: float | None = None
    format_numbers: bool = False
    align_by_type: bool = False
    index_names: bool = False
    style: Callable[[Table], object] | None = None


#: The "report" theme: booktabs rules, formatted and aligned numbers.
report_theme = Theme(
    header=booktabs,
    na_rep="\N{EN DASH}",
    format_numbers=True,
    align_by_type=True,
    index_names=True,
)

#: Height of a body or title row in "minimal" and "striped", in base row heights.
_ROW_HEIGHT = 1.3


def _body_runs(t: Table) -> list[list[int]]:
    """Return the drawn body rows, split at each title and empty row."""
    runs: list[list[int]] = [[]]
    for row, track in enumerate(t.spec.drawn_rows):
        if track.region is Region.BODY:
            runs[-1].append(row)
        elif runs[-1]:
            runs.append([])
    return runs


def _raise_rows(t: Table) -> None:
    """Give body and title rows more height, unless the row style set one."""
    given = _sizes.of(t).rows
    for row, track in enumerate(t.spec.drawn_rows):
        if track.region in (Region.BODY, Region.TITLE) and row not in given:
            t.cells[row, :].set(height=_ROW_HEIGHT)


def _minimal(t: Table) -> None:
    n_header, n_rows = t.spec.n_header, t.spec.shape[0]
    if n_header:
        t.cells[:n_header, :].set(color="0.4")
    _raise_rows(t)
    # a line below each row but the last, title rows included
    first = max(n_header - 1, 0)
    if first < n_rows - 1:
        lined = t.cells[first : n_rows - 1, :]
        lined.set(visible_edges="B", edgecolor="0.85", linewidth=0.6)


def _striped(t: Table) -> None:
    _raise_rows(t)
    for run in _body_runs(t):
        for row in run[::2]:
            t.cells[row, :].set(facecolor="0.95")
    if t.spec.n_header:
        t.cells[: t.spec.n_header, :].set(fontweight="bold")


#: The "minimal" theme: a grey header and thin grey lines between the rows.
minimal_theme = replace(
    report_theme, header=HeaderStyle(header_rule=False), style=_minimal
)

#: The "striped" theme: a bold header over a rule, every other row shaded.
striped_theme = replace(
    report_theme,
    header=HeaderStyle(rule_width=1.2, span_rules=True, trim_span_rules=True),
    style=_striped,
)

_THEMES: dict[str, Theme] = {
    "report": report_theme,
    "minimal": minimal_theme,
    "striped": striped_theme,
}


def register_theme(name: str, theme: Theme, *, force: bool = False) -> None:
    """Give a theme a name, for ``mtk.table(df, theme=name)``.

    Parameters
    ----------
    name : str
        Name of the theme.
    theme : Theme
        Theme to register.
    force : bool
        If True, replace a registered theme of that name.

    Raises
    ------
    ValueError
        If the name is taken and `force` is False.
    """
    if not isinstance(theme, Theme):
        raise TypeError(f"theme must be a Theme, not a {type(theme).__name__}")
    if name in _THEMES and not force:
        raise ValueError(f"theme {name!r} is already registered; use force=True")
    _THEMES[name] = theme


def get(theme: str | Theme) -> Theme:
    """Return a theme, or the registered theme of a name."""
    if isinstance(theme, Theme):
        return theme
    if theme not in _THEMES:
        known = ", ".join(repr(n) for n in _THEMES)
        raise ValueError(f"theme {theme!r}: use a Theme or one of {known}")
    return _THEMES[theme]


def draw_style(t: Table, theme: Theme) -> None:
    """Call the style function of a theme on a drawn table."""
    if theme.style is None:
        return
    before = {id(layer) for layer in t.layers}
    t._in_theme = True
    try:
        theme.style(t)
    finally:
        t._in_theme = False
        # also after an error: what was drawn belongs to the theme
        t._theme_layers = [each for each in t.layers if id(each) not in before]


def remove_style(t: Table) -> None:
    """Remove the layers that the style function of the theme made."""
    for layer in t._theme_layers:
        # the caller may have removed it
        if layer.parent is not None:
            layer.remove()
    t._theme_layers = []


def is_number(values: pd.Series | pd.Index) -> bool:
    """Return True for an int or float dtype; bool is not a number here."""
    dtype = values.dtype
    numeric = pd.api.types.is_numeric_dtype(dtype)
    result = numeric and not pd.api.types.is_bool_dtype(dtype)
    return result


def decimals(values: pd.Series) -> int:
    """Return the decimals of a float column.

    The fewest decimals, 0 to `MAX_DECIMALS`, that show every value exactly. If
    there are none, `SIGNIFICANT` digits of the median absolute value, clamped to
    0 to `MAX_DECIMALS`.
    """
    finite = values.dropna().astype(float)
    finite = finite[np.isfinite(finite)]
    if finite.empty:
        return 0
    for d in range(MAX_DECIMALS + 1):
        if np.allclose(finite.round(d), finite, rtol=0, atol=1e-9 * 10**-d):
            return d
    median = float(finite.abs().median())
    if median == 0:
        return MAX_DECIMALS
    digits = SIGNIFICANT - 1 - math.floor(math.log10(median))
    result = min(max(digits, 0), MAX_DECIMALS)
    return result


def is_years(values: pd.Series) -> bool:
    """Return True if every value is a whole number in `YEARS`; NaN may occur."""
    numbers = values.dropna().astype(float)
    if numbers.empty:
        return False
    first, last = YEARS
    result = numbers.between(first, last).all() and (numbers % 1 == 0).all()
    return bool(result)


def formats(body: pd.DataFrame) -> dict[Hashable, Callable[[Any], str]]:
    """Return a formatter for each number column of `body`, by column label."""
    found: dict[Hashable, Callable[[Any], str]] = {}
    for c, label in enumerate(body.columns):
        column = body.iloc[:, c]
        if not is_number(column) or label in found:
            continue
        if is_years(column):
            found[label] = formatters.fmt_number(0, thousands=None)
        elif pd.api.types.is_integer_dtype(column.dtype):
            found[label] = formatters.fmt_number(0)
        else:
            found[label] = formatters.fmt_number(decimals(column))
    return found


def label_ha(body: pd.DataFrame) -> str:
    """Return the alignment of the label columns: right for a numeric index."""
    index = body.index
    levels = (
        [index.get_level_values(i) for i in range(index.nlevels)]
        if isinstance(index, pd.MultiIndex)
        else [index]
    )
    numeric = all(is_number(level) for level in levels)
    return "right" if numeric else "left"


def write_index_names(parts: Parts) -> None:
    """Write the index names in the bottom header row of the label columns."""
    spec = parts.spec
    if not spec.n_header or not spec.n_label_cols:
        return
    names = list(parts.body.index.names)
    row = spec.n_header - 1
    if spec.n_label_cols == 1:
        # the label column shows the labels of the innermost level
        corner = {0: names[-1]}
    else:
        corner = dict(enumerate(names[: spec.n_label_cols]))
    for col, name in corner.items():
        if name is not None:
            parts.texts[row][spec.label_col(col)] = str(name)


def align(t: Table, parts: Parts, *, body: bool, header: bool, labels: bool) -> None:
    """Align numbers right and other values left, through `Selection.set`."""
    spec, data = t.spec, t.data
    has = {c: is_number(data.iloc[:, c]) for c in range(data.shape[1])}
    if body:
        for c, numeric in has.items():
            t.iloc[:, [c]].set(ha="right" if numeric else "left")
    label = label_ha(data)
    if labels and spec.n_label_cols:
        t.labels[:].set(ha=label)
    if not header or not spec.n_header:
        return
    for span in parts.header.spans:
        if span.width == 1:
            ha = "right" if has[span.start_col] else "left"
            t.cells[span.level, spec.drawn_col(span.start_col)].set(ha=ha)
    if spec.n_label_cols:
        t.cells[0 : spec.n_header, 0 : spec.n_label_cols].set(ha=label)
