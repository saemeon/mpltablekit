"""Themes: named bundles of defaults that `table` applies while it builds a table."""

from __future__ import annotations

import math
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from . import formatters
from ._select.headers import HeaderStyle, booktabs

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
    """Defaults that `table` applies; arguments the caller passes win.

    Parameters
    ----------
    header : HeaderStyle or None
        Header style if the caller gives none.
    na_rep : str or None
        Text of a missing value if the caller gives none.
    formats : bool
        If True, number columns get `fmt_number` with decimals by column.
    align : bool
        If True, numbers align right and other values left, in the body, in the
        header cells over one column and in the label columns.
    index_names : bool
        If True, the index names are written in the corner cells.
    """

    header: HeaderStyle | None = None
    na_rep: str | None = None
    formats: bool = False
    align: bool = False
    index_names: bool = False


THEMES: dict[str, Theme] = {
    "report": Theme(
        header=booktabs,
        na_rep="\N{EN DASH}",
        formats=True,
        align=True,
        index_names=True,
    ),
}


def get(name: str) -> Theme:
    """Return the theme of a name; raise ValueError for an unknown name."""
    if name not in THEMES:
        known = ", ".join(repr(n) for n in THEMES)
        raise ValueError(f"theme {name!r}: use one of {known}")
    return THEMES[name]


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
