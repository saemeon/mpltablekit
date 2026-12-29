"""Content layers: layers in the table layout, which size their cells.

A content layer reports the size it needs (`Layer.get_required_width`,
`Layer.get_required_height`); `_sizes.layout` asks it next to the cell texts. It
hides the text of its cells: a hidden text measures as an empty box in
matplotlib, so it needs no room, and `Selection.set` refuses to change it. The
registry is ``Sizes.content``.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import TYPE_CHECKING, Any, cast

from . import _sizes
from ._backend import CONTENT_ZORDER

if TYPE_CHECKING:
    from matplotlib.text import Text

    from ._table import Table
    from .layers import Layer


def set_content(table: Table, layer: Layer, on: bool) -> None:
    """Add a layer to the layout of a table, or take it out.

    In the layout, the layer's artists move to `CONTENT_ZORDER` and the texts of
    its cells are hidden; out of it, both are as before.

    Raises
    ------
    NotImplementedError
        If the table's back end places its own cells (plottable).
    """
    sizes = getattr(table.backend, "sizes", None)
    if sizes is None:
        msg = (
            f"{type(table.backend).__name__} places its own cells and keeps no "
            "row heights or column widths, so a layer cannot make room in it; "
            "size the cells with the back end (plottable: ColumnDefinition)"
        )
        raise NotImplementedError(msg)
    positions = layer.selection.positions
    if on:
        # the z-orders to go back to; a private note of this module on the layer
        cast(Any, layer)._mtk_zorders = [
            artist.get_zorder() for artist in layer.artists
        ]
        for artist in layer.artists:
            artist.set_zorder(CONTENT_ZORDER)
        for position in positions:
            sizes.content.setdefault(position, []).append(layer)
    else:
        zorders = getattr(layer, "_mtk_zorders", [])
        for artist, zorder in zip(layer.artists, zorders, strict=False):
            artist.set_zorder(zorder)
        for position in positions:
            found = sizes.content.get(position, [])
            if layer in found:
                found.remove(layer)
            if not found:
                sizes.content.pop(position, None)
    for row, col in positions:
        hidden = (row, col) in sizes.content
        cell = table.backend.cell(row, col)
        # the cell asks its content layers under the auto font size
        cast(Any, cell)._mtk_content = tuple(sizes.content.get((row, col), ()))
        # toggle only what a content layer hid, so a text hidden by hand stays so
        if getattr(cell, "_mtk_hidden", False) != hidden:
            cast(Any, cell)._mtk_hidden = hidden
            cell.get_text().set_visible(not hidden)
    table.artist.stale = True


def check_text(table: Table, positions: Sequence[tuple[int, int]]) -> None:
    """Raise if a content layer hides the text of one of the cells.

    Raises
    ------
    ValueError
        If a cell at one of `positions` has a content layer.
    """
    sizes = getattr(table.backend, "sizes", None)
    if sizes is None:
        return
    for position in positions:
        layers = sizes.content.get(position)
        if layers:
            name = layers[0].label or type(layers[0]).__name__
            msg = (
                f"cannot set the text of cell {position}: the content layer "
                f"{name!r} hides it. Change the layer, or remove it (or call "
                "set_in_layout(False)) first"
            )
            raise ValueError(msg)


#: Text keys that a copy of a cell text in a content layer follows: the box sits
#: by the cell's horizontal alignment and scales with its font size.
COPY_FOLLOWS = frozenset({"horizontalalignment", "fontsize"})


def check_copies(
    table: Table, positions: Sequence[tuple[int, int]], keys: Collection[str]
) -> None:
    """Raise if a content layer shows a copy of the text of one of the cells.

    `icons` and `delta_arrows` with ``in_layout=True`` draw a copy of the cell
    text, made when the verb is called (``layer._mtk_text_copy`` holds the
    verb). A text key other than those in `COPY_FOLLOWS` would change only the
    hidden cell text.

    Raises
    ------
    ValueError
        If a cell at one of `positions` has such a layer and `keys` holds a key
        that the copy does not follow.
    """
    refused = sorted(set(keys) - COPY_FOLLOWS)
    sizes = getattr(table.backend, "sizes", None)
    if not refused or sizes is None:
        return
    for position in positions:
        for layer in sizes.content.get(position, ()):
            verb = getattr(layer, "_mtk_text_copy", None)
            if verb is None:
                continue
            msg = (
                f"cannot set {', '.join(refused)} of cell {position}: "
                f"{verb}(in_layout=True) shows a copy of the cell text, made when "
                f"{verb} was called, and the copy does not change with the cell "
                f"text; style the cells before you call {verb} with in_layout=True"
            )
            raise ValueError(msg)


def padded_width(table: Table, row: int, col: int, width: float) -> float:
    """Return the cell width that content of `width` needs, by the cell's padding.

    In display units, as `width`. A cell text pads by the same rule.
    """
    cell = table.backend.cell(row, col)
    padded = getattr(cell, "_mtk_padded", None)
    return width if padded is None else padded(width)


def cell_text(table: Table, row: int, col: int) -> Text:
    """Return the text artist of a drawn cell, hidden or not."""
    cell = table.backend.cell(row, col)
    # plottable's cells keep their text as an attribute
    get_text = getattr(cell, "get_text", None)
    return get_text() if get_text is not None else cast(Any, cell).text


def text_pads(table: Table, row: int, col: int, renderer) -> tuple[float, float, float]:
    """Return the padding of a cell's text at the left and the right, and its rise.

    In display units. The rise is how far unequal pads above and below move it up.
    """
    cell = table.backend.cell(row, col)
    pad = getattr(cell, "_mtk_pad_px", None)
    if pad is None:
        return 0.0, 0.0, 0.0
    rise = _sizes.get_rise(cell, cell_text(table, row, col))
    em = renderer.points_to_pixels(cast(Any, cell).get_fontsize())
    return float(pad("left", renderer)), float(pad("right", renderer)), rise * em


def row_height(table: Table, rows: Sequence[int], renderer) -> float:
    """Return the set height of drawn rows, in display units.

    The base row height times the factor set with ``Selection.set(height=)``,
    summed over `rows`; not the drawn height, which content may grow.
    """
    sizes = _sizes.of(table)
    base = _sizes.ROW_EM * renderer.points_to_pixels(sizes.fontsize)
    return sum(sizes.rows.get(row, 1.0) * base for row in rows)


def text_height(text: Text, renderer) -> float:
    """Return the row height a text needs, in display units, as a cell text's.

    The base row height at the text's own font size, plus the extra lines.
    """
    fontsize = float(text.get_fontsize())
    base = _sizes.ROW_EM * renderer.points_to_pixels(fontsize)
    return base + _sizes.extra_height(text, None, renderer)


__all__: Sequence[str] = []
