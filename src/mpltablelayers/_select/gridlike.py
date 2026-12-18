"""The grid protocol and the functions through which the engine reads a grid.

The selectors read a grid only through these functions, so they work on any
object with the members of `GridLike`, not only on `TableSpec`.
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from typing import Any, Protocol, runtime_checkable

import pandas as pd

from .spec import Region, TableSpec, _data_pos

__all__ = [
    "GridLike",
    "TrackLike",
    "data_key",
    "drawn_col",
    "drawn_row",
    "empty_keys",
    "empty_rows",
    "header_row",
    "label_col",
    "n_header",
    "n_label_cols",
    "region",
    "shape",
    "title_rows",
]


class TrackLike(Protocol):
    """One drawn row or column of a grid, as `Track`."""

    @property
    def region(self) -> str: ...

    @property
    def pos(self) -> int: ...


@runtime_checkable
class GridLike(Protocol):
    """Drawn grid of a table, as the selection engine reads it.

    `TableSpec` is one; any object with these members is another, so `Cells` and
    the selectors work on the grid of another table builder.

    Attributes
    ----------
    index : pandas.Index
        Row keys of the data, in drawn order. Keys may repeat.
    columns : pandas.Index
        Column keys of the data, in drawn order.
    drawn_rows : sequence of track
        Drawn rows, from the top. Each track has a ``region`` (a `Region` value
        or the same string: ``"header"``, ``"title"``, ``"empty"`` or ``"body"``)
        and a ``pos`` (int), as `Track`.
    drawn_cols : sequence of track
        Drawn columns, from the left, as `drawn_rows`; the regions are
        ``"label"``, ``"empty"`` or ``"body"``.
    title_labels : sequence of hashable
        Label of each title row, from the top.

    Notes
    -----
    Empty rows of a grid have no keys, unless the grid is a `TableSpec` with
    ``RowLayout.empty_index``: a row key reaches only the data rows.
    """

    @property
    def index(self) -> pd.Index: ...

    @property
    def columns(self) -> pd.Index: ...

    @property
    def drawn_rows(self) -> Sequence[TrackLike]: ...

    @property
    def drawn_cols(self) -> Sequence[TrackLike]: ...

    @property
    def title_labels(self) -> Sequence[Hashable]: ...


def shape(grid: GridLike) -> tuple[int, int]:
    """Return the number of drawn rows and columns."""
    return len(grid.drawn_rows), len(grid.drawn_cols)


def n_header(grid: GridLike) -> int:
    """Return the number of header rows."""
    return len(_where(grid.drawn_rows, Region.HEADER))


def n_label_cols(grid: GridLike) -> int:
    """Return the number of row-label columns."""
    return len(_where(grid.drawn_cols, Region.LABEL))


def header_row(grid: GridLike, level: int) -> int:
    """Return the drawn row of a header level; negative levels count from the end."""
    return _of_level(grid.drawn_rows, Region.HEADER, level, "header level")


def label_col(grid: GridLike, level: int) -> int:
    """Return the drawn column of a label column; negative levels count from the end."""
    return _of_level(grid.drawn_cols, Region.LABEL, level, "label column")


def drawn_row(grid: GridLike, pos: int) -> int:
    """Return the drawn row of a data row position."""
    rows = _body_rows(grid)
    return rows[_data_pos(pos, len(grid.index), "data row")]


def drawn_col(grid: GridLike, pos: int) -> int:
    """Return the drawn column of a data column position."""
    cols = _body_cols(grid)
    return cols[_data_pos(pos, len(grid.columns), "data column")]


def region(grid: GridLike, row: int, col: int) -> tuple[str, str]:
    """Return the region of the row and of the column of a drawn cell."""
    return grid.drawn_rows[row].region, grid.drawn_cols[col].region


def data_key(grid: GridLike, row: int, col: int) -> tuple[Any, Any] | None:
    """Return the row and column key of a drawn body cell, or None outside the body."""
    row_track, col_track = grid.drawn_rows[row], grid.drawn_cols[col]
    if row_track.region != Region.BODY or col_track.region != Region.BODY:
        return None
    return grid.index[row_track.pos], grid.columns[col_track.pos]


def title_rows(grid: GridLike) -> list[int]:
    """Return the drawn rows of the title rows, from the top."""
    return list(_where(grid.drawn_rows, Region.TITLE))


def empty_rows(grid: GridLike) -> list[int]:
    """Return the drawn rows of the empty rows, from the top."""
    return list(_where(grid.drawn_rows, Region.EMPTY))


def empty_keys(grid: GridLike) -> pd.Series:
    """Return the drawn rows of the empty rows with a key, indexed by their keys."""
    if isinstance(grid, TableSpec):
        return grid._empty_keys
    return pd.Series([], dtype=int)


def _body_rows(grid: GridLike) -> tuple[int, ...]:
    """Return the drawn row of each data row; cached on a TableSpec."""
    if isinstance(grid, TableSpec):
        return grid._body_rows
    return _where(grid.drawn_rows, Region.BODY)


def _body_cols(grid: GridLike) -> tuple[int, ...]:
    """Return the drawn column of each data column; cached on a TableSpec."""
    if isinstance(grid, TableSpec):
        return grid._body_cols
    return _where(grid.drawn_cols, Region.BODY)


def _where(tracks: Sequence[TrackLike], name: str) -> tuple[int, ...]:
    # Region is a StrEnum, so a Region and its string compare equal
    return tuple(i for i, t in enumerate(tracks) if t.region == name)


def _of_level(tracks: Sequence[TrackLike], name: str, level: int, what: str) -> int:
    found = {t.pos: i for i, t in enumerate(tracks) if t.region == name}
    return found[_data_pos(level, len(found), what)]
