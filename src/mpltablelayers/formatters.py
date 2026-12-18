"""Number formatters: callables that turn a cell value into its text."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import matplotlib as mpl
import pandas as pd

__all__ = ["fmt_number", "fmt_percent"]

MINUS = "\N{MINUS SIGN}"


class _Formatter:
    """A callable ``value -> str`` with a text for missing values.

    `table` reads `na_rep`: if None, the table's own ``na_rep`` applies.
    """

    def __init__(
        self,
        decimals: int,
        *,
        scale: float,
        suffix: str,
        sign: bool,
        thousands: str | None,
        decimal: str,
        na_rep: str | None,
    ) -> None:
        if decimals < 0:
            raise ValueError(f"decimals={decimals}: give 0 or more")
        self.decimals = decimals
        self.scale = scale
        self.suffix = suffix
        self.sign = sign
        self.thousands = thousands
        self.decimal = decimal
        self.na_rep = na_rep

    def __call__(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        if _is_missing(value):
            return "" if self.na_rep is None else self.na_rep
        if self.scale != 1:
            value = value * self.scale
        group = "," if self.thousands is not None else ""
        text = f"{abs(value):{group}.{self.decimals}f}"
        # Swap through a placeholder, so "." as thousands and "," as decimal work.
        text = text.replace(",", "\0").replace(".", self.decimal)
        text = text.replace("\0", self.thousands or "")
        # A value that rounds to zero has no sign: "0.0", not "-0.0" or "+0.0".
        rounds_to_zero = float(f"{abs(value):.{self.decimals}f}") == 0
        if value < 0 and not rounds_to_zero:
            minus = MINUS if mpl.rcParams["axes.unicode_minus"] else "-"
            text = minus + text
        elif self.sign and value > 0 and not rounds_to_zero:
            text = "+" + text
        result = text + self.suffix
        return result

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(decimals={self.decimals}, scale={self.scale}, "
            f"suffix={self.suffix!r}, sign={self.sign}, "
            f"thousands={self.thousands!r}, decimal={self.decimal!r}, "
            f"na_rep={self.na_rep!r})"
        )


def fmt_number(
    decimals: int = 2,
    *,
    sign: bool = False,
    thousands: str | None = ",",
    decimal: str = ".",
    na_rep: str | None = None,
) -> Callable[[Any], str]:
    """Return a function that writes a number with fixed decimals.

    Use the function in the ``formats`` of `table`, or as a text in
    `Selection.set`, e.g. ``t.loc[["Revenue"], :].set(text=mtl.fmt_number(1))``
    for a precision per row. A negative value starts with a true minus sign
    (U+2212) if ``rcParams["axes.unicode_minus"]`` is True when the value is
    written, else with a hyphen. A value that rounds to zero has no sign. A
    string passes through unchanged.

    Parameters
    ----------
    decimals : int
        Number of digits after the decimal mark.
    sign : bool
        If True, a positive value starts with a plus sign.
    thousands : str or None
        Thousands separator, e.g. ``","``, ``"."`` or a thin space ``"\\u2009"``.
        If None, no separator.
    decimal : str
        Decimal mark.
    na_rep : str, optional
        Text of a missing value (NaN, None, NA). If None, the ``na_rep`` of
        `table` in ``formats``, and an empty text elsewhere. `Selection.set`
        calls the function on a missing value only with ``na_action=None``.

    Returns
    -------
    callable
        Function of one value that returns its text.

    Raises
    ------
    ValueError
        If `decimals` is negative.

    See Also
    --------
    fmt_percent : Write a share as a percentage.

    Examples
    --------
    >>> import mpltablelayers as mtl
    >>> mtl.fmt_number(1)(-1234.56)
    '−1,234.6'
    >>> mtl.fmt_number(1, sign=True, thousands="'")(1234.56)
    "+1'234.6"
    """
    formatter = _Formatter(
        decimals,
        scale=1,
        suffix="",
        sign=sign,
        thousands=thousands,
        decimal=decimal,
        na_rep=na_rep,
    )
    return formatter


def fmt_percent(
    decimals: int = 0,
    *,
    scale: float = 100,
    sign: bool = False,
    thousands: str | None = ",",
    decimal: str = ".",
    na_rep: str | None = None,
) -> Callable[[Any], str]:
    """Return a function that writes a share as a percentage.

    The value is multiplied by `scale` and written as `fmt_number` writes it,
    followed by ``"%"``: 0.125 gives ``"12.5%"`` with one decimal. For values
    that are already in percent, set ``scale=1``, or use `fmt_number` and put
    the unit in the header.

    Parameters
    ----------
    decimals : int
        Number of digits after the decimal mark.
    scale : float
        Factor applied to the value before it is written.
    sign : bool
        If True, a positive value starts with a plus sign.
    thousands : str or None
        Thousands separator, e.g. ``","``, ``"."`` or a thin space ``"\\u2009"``.
        If None, no separator.
    decimal : str
        Decimal mark.
    na_rep : str, optional
        Text of a missing value (NaN, None, NA). If None, the ``na_rep`` of
        `table` in ``formats``, and an empty text elsewhere. `Selection.set`
        calls the function on a missing value only with ``na_action=None``.

    Returns
    -------
    callable
        Function of one value that returns its text.

    Raises
    ------
    ValueError
        If `decimals` is negative.

    See Also
    --------
    fmt_number : Write a number with fixed decimals.

    Examples
    --------
    >>> import mpltablelayers as mtl
    >>> mtl.fmt_percent(1)(0.125)
    '12.5%'
    >>> mtl.fmt_percent(1, scale=1, sign=True)(-3.04)
    '−3.0%'
    """
    formatter = _Formatter(
        decimals,
        scale=scale,
        suffix="%",
        sign=sign,
        thousands=thousands,
        decimal=decimal,
        na_rep=na_rep,
    )
    return formatter


def _is_missing(value: Any) -> bool:
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
