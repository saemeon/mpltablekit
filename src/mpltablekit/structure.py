"""Row structure verbs: indent row labels, insert title rows and empty rows.

They change the row layout of a drawn table, so a plain row index needs no
fillers or title levels. A row MultiIndex gives the same layout without them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Hashable

    from .grid import Selection

__all__ = ["indent", "insert_empty_row", "insert_title_row"]


def indent(selection: Selection, steps: int = 1) -> Selection:
    """Indent the row labels of the selected rows.

    Natural mode: per row; each data row with a selected cell (a label cell or
    a body cell) changes its indent level once, so there is no ``per=``.

    The level of a row changes by `steps` and is never below 0. One step is the
    ``indent`` of the table's `RowStyle`, in em; without a row style it is 1 em,
    and the first call draws the labels as `indented_rows` draws them: every
    row label becomes left-aligned, not only the selected ones, and the levels
    of a row MultiIndex become indents too. A row above a row with a larger level
    becomes a parent, so ``RowStyle(parent_bold=True)`` draws it bold. The
    label column fits the labels again at the next draw.

    `indent` changes no drawn row, so it works at any time, also after `set`
    and layers, and selections stay valid.

    Parameters
    ----------
    selection : Selection
        Cells of the rows to indent. Cells of header, title and empty rows do
        not count.
    steps : int
        Number of steps to add to the level; negative to indent less.

    Returns
    -------
    Selection
        The selection itself, so calls chain.

    Raises
    ------
    ValueError
        If the selection holds cells but none of a data row, or the row style
        is `label_columns`, which has one label column per level.
    NotImplementedError
        On a wrapped plottable table.

    Examples
    --------
    >>> t.rows[["Hillford", "Lakeside"]].indent()
    >>> t.rows[lambda d: ~d.index.isin(["North", "South"])].indent()
    >>> t.iloc[3:6].indent(2).indent(-1)
    """
    selection.get_table()._indent(selection, steps)
    return selection


def insert_title_row(
    selection: Selection, text: str, where: str = "above"
) -> Selection:
    """Insert a title row above or below the selected rows.

    Natural mode: per group; one title row above the first selected row, or
    below the last, so there is no ``per=``.

    The title spans the full width, as the title rows of a row MultiIndex. It
    is bold and flush left, with the ``title_props`` of the table's `RowStyle`
    on top: a style that sets ``fontweight`` decides the weight. Select it later with
    ``t.titles[text]``.

    The table draws its grid again, with the arguments of `table`, so a theme
    and the header and row styles follow the new rows. Insert rows first: after
    a `Selection.set` (also `bold`, `italic`, `color`), a layer or an
    ``align_*`` call, the verb raises. ``t.frame`` texts stay. ``t.loc``,
    ``t.iloc`` and ``t.data`` do not change; ``t.cells`` counts the new row. A
    selection taken before the call is no longer valid: select again.

    Parameters
    ----------
    selection : Selection
        Cells of data rows, or for ``where="above"`` of title rows.
    text : str
        Text of the title.
    where : {"above", "below"}
        Side of the selected rows, as in `rule`. Among the rows inserted
        between two data rows, empty rows stand above title rows.

    Returns
    -------
    Selection
        Every cell of the new title row.

    Raises
    ------
    RuntimeError
        If the table is already styled or aligned.
    ValueError
        If the selection is empty, its first (or last) row is a header row or
        an empty row, or the row style is `label_columns`, which has no title
        rows.
    NotImplementedError
        On a wrapped plottable table.

    Examples
    --------
    >>> t = mtk.table(income, header=mtk.booktabs)
    >>> t.rows["Products"].insert_title_row("Revenue")
    >>> t.rows["Staff"].insert_title_row("Costs").insert_empty_row()
    >>> t.titles["Revenue"].set(color="C0")
    """
    table = selection.get_table()
    row = table._insert_row(selection, "insert_title_row", where, text=text)
    return row


def insert_empty_row(
    selection: Selection,
    where: str = "above",
    height: float = 1.0,
    key: Hashable | None = None,
) -> Selection:
    """Insert an empty row above or below the selected rows.

    Natural mode: per group; one empty row above the first selected row, or
    below the last, so there is no ``per=``.

    The row holds no text. With a `key`, ``t.rows[key]`` and ``t.loc[key]``
    select it, as the empty rows of the row index; the key stays valid through
    later inserts. Without a key, select it with ``t.cells``, or keep the
    returned selection. For the rest it follows `insert_title_row`: the table
    draws its grid again, so insert rows before you style the table.

    Parameters
    ----------
    selection : Selection
        Cells of data rows, or for ``where="above"`` of title rows.
    where : {"above", "below"}
        Side of the selected rows, as in `rule`. Among the rows inserted
        between two data rows, empty rows stand above title rows.
    height : float
        Height of the row, as a multiple of the height of a body row.
    key : hashable, optional
        Key of the row, e.g. ``"_chart"``. On a row MultiIndex, a tuple with
        one label per level, or a label that is padded with ``""``. If None,
        the row has no key.

    Returns
    -------
    Selection
        Every cell of the new empty row.

    Raises
    ------
    RuntimeError
        If the table is already styled or aligned.
    TypeError
        If `key` is no label, e.g. a list.
    ValueError
        If the selection is empty, its first (or last) row is a header row or
        an empty row, the row style is `label_columns`, or `key` already
        reaches a data row or an empty row.
    NotImplementedError
        On a wrapped plottable table.

    Examples
    --------
    >>> t.rows["Staff"].insert_empty_row()
    >>> t.iloc[-1].insert_empty_row("below", height=2.5, key="_chart")
    >>> t.rows["_chart"].add_row_axes()
    """
    table = selection.get_table()
    row = table._insert_row(
        selection, "insert_empty_row", where, height=height, key=key
    )
    return row
