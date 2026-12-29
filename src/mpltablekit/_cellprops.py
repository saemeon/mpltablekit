"""Set properties on the cells of a selection: the cell, its text, its row and column.

`apply` is what `Selection.set` does. A text that spans several cells (a header
label over its columns, a title text) is a `SpanText`; it counts as the text of
every cell it covers, so a text property set on any of them reaches it.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, cast

import mplfigurekit as mfk
import pandas as pd
from matplotlib import cbook
from matplotlib.patches import Patch
from matplotlib.text import Text
from matplotlib.transforms import ScaledTranslation

from . import _content, _sizes
from ._backend import VPAD_EM, PlottableBackend, get_figure
from ._select.spec import Region
from .formatters import _Formatter

if TYPE_CHECKING:
    from ._table import Table
    from .grid import Selection

#: Keys set on the cell's patch.
PATCH_KEYS = frozenset(
    {"facecolor", "edgecolor", "linewidth", "linestyle", "fill", "hatch", "antialiased"}
)
#: Keys of the edges of a cell, which `visible_edges` shows or hides.
EDGE_KEYS = frozenset({"edgecolor", "linewidth", "linestyle"})
#: Keys of the text padding on one side -> the side.
PAD_SIDES = {f"pad_{side}": side for side in ("left", "right", "top", "bottom")}
#: Keys set as attributes of the cell.
CELL_ATTRS = frozenset({"visible_edges", "pad", *PAD_SIDES})
#: Keys of the text of a cell (`_celltext.CellText`) that a plain Text lacks.
CELL_TEXT_KEYS = frozenset({"max_lines"})
#: Keys that a plottable table cannot take: plottable places its own cells.
PLOTTABLE_REFUSED = frozenset(
    {
        "height",
        "width",
        "verticalalignment",
        "pad",
        "visible_edges",
        "max_lines",
        *PAD_SIDES,
    }
)


def split(
    props: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Split properties into those of the cell, its text and its rows and columns.

    matplotlib's aliases (``fc``, ``lw``, ``ha``, ``va``, ...) become full names.
    A key that a cell and a text both have (``color``, ``alpha``, ``visible``)
    goes to the text.

    Raises
    ------
    AttributeError
        If a key is neither a cell nor a text property.
    """
    props = cbook.normalize_kwargs(props, Patch)
    props = cbook.normalize_kwargs(props, Text)
    cell, text, row = {}, {}, {}
    for key, value in props.items():
        if key in PATCH_KEYS or key in CELL_ATTRS:
            cell[key] = value
        elif key in ("height", "width"):
            row[key] = value
        elif key in CELL_TEXT_KEYS or hasattr(Text, f"set_{key}"):
            text[key] = value
        else:
            msg = f"Selection.set() got an unexpected keyword argument {key!r}"
            raise AttributeError(msg)
    return cell, text, row


def apply(
    sel: Selection,
    props: dict[str, Any],
    *,
    na_action: str | None = None,
    pass_cell: bool = False,
) -> None:
    """Set `props` on every cell of `sel`; see `Selection.set`."""
    if na_action not in ("ignore", None):
        raise ValueError(f"na_action {na_action!r}: use 'ignore' or None")
    # refuse an unknown key before anything is set
    cell_props, text_props, _ = split(props)
    # the cells that change: with "ignore", those with a value
    changed = _with_value(sel) if na_action == "ignore" and sel.positions else sel
    if text_props and changed.positions:
        # a copy of the text in a content layer: refuse before any cell changes
        _content.check_copies(sel.get_table(), changed.positions, text_props.keys())
    if isinstance(props.get("text"), list | tuple):
        # refuse a wrong part before anything is set
        mfk.RichText(0, 0, props["text"])
    if "text" in props and changed.positions:
        # a text hidden by a content layer: refuse before any cell changes
        _content.check_text(sel.get_table(), changed.positions)
    funcs = {key: value for key, value in props.items() if callable(value)}
    fixed = {key: value for key, value in props.items() if key not in funcs}
    _apply(changed, fixed)
    if funcs:
        # the whole selection: its body cells decide which cells a callable sees
        _apply_callables(sel, funcs, na_action, pass_cell)
    if cell_props.keys() & EDGE_KEYS:
        _warn_hidden_edges(changed, cell_props)


def _with_value(sel: Selection) -> Selection:
    """Return the cells of `sel` whose value is not missing."""
    positions = tuple(
        position
        for position, value in zip(sel.positions, sel.values, strict=True)
        if not _is_missing(value)
    )
    return sel._with(positions)


def _apply_callables(
    sel: Selection, funcs: dict[str, Any], na_action: str | None, pass_cell: bool
) -> None:
    """Set each property to its callable of the value, cell by cell."""
    cells = [
        (position, value)
        for position, value in zip(sel.positions, sel.values, strict=True)
        if _is_body(sel, position)
    ]
    if not cells:
        # a selection of header, label and title cells runs on their labels
        cells = list(zip(sel.positions, sel.values, strict=True))
    for position, value in cells:
        missing = _is_missing(value)
        if na_action == "ignore" and missing:
            continue
        cell = sel._with((position,))
        arg = cell if pass_cell else value
        resolved = {
            key: func(arg)
            for key, func in funcs.items()
            if not (missing and _keeps_missing(func))
        }
        resolved = {key: v for key, v in resolved.items() if v is not None}
        if resolved:
            _apply(cell, resolved)


def _keeps_missing(func: Any) -> bool:
    """Whether `func` is a formatter with no text of its own for a missing value.

    The cell then keeps its text, e.g. the ``na_rep`` of the table.
    """
    return isinstance(func, _Formatter) and func.na_rep is None


def shown_text(table: Table, row: int, col: int) -> str:
    """Return the text drawn in a cell: a text over several cells if one covers it."""
    covering = table._span_texts.get((row, col), [])
    if covering:
        return covering[0].text.get_text()
    cell = table.backend.cell(row, col)
    if isinstance(table.backend, PlottableBackend):
        text = getattr(cell, "text", None)
        return "" if text is None else text.get_text()
    return cell.get_text().get_text()


def _is_body(sel: Selection, position: tuple[int, int]) -> bool:
    row, col = position
    row_track, col_track = sel.spec.drawn_rows[row], sel.spec.drawn_cols[col]
    return row_track.region == Region.BODY and col_track.region == Region.BODY


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _apply(sel: Selection, props: dict[str, Any]) -> None:
    cell_props, text_props, row_props = split(props)
    if not sel.positions:
        return
    table = sel.get_table()
    if isinstance(table.backend, PlottableBackend):
        _apply_plottable(table.backend, sel, cell_props, text_props, row_props)
        return
    if "fontsize" in text_props:
        _warn_auto_fontsize(table)
    attrs = {key: cell_props.pop(key) for key in CELL_ATTRS & cell_props.keys()}
    spans: dict[int, SpanText] = {}
    for row, col in sel.positions:
        cell = table.backend.cell(row, col)
        if cell_props:
            cell.set(**cell_props)
        if "visible_edges" in attrs:
            cell.visible_edges = attrs["visible_edges"]
        if attrs.keys() & {"pad", *PAD_SIDES}:
            _set_pads(cell, attrs)
        covering = table._span_texts.get((row, col), [])
        for span in covering:
            spans[id(span)] = span
        if text_props and not covering:
            cell.get_text().set(**text_props)
    if text_props:
        for span in spans.values():
            span.set(text_props)
    if row_props:
        sizes = _sizes.of(table)
        if "height" in row_props:
            for row in sel.rows:
                sizes.rows[row] = row_props["height"]
        if "width" in row_props:
            for col in sel.cols:
                sizes.cols[col] = row_props["width"]
        table.artist.stale = True


def _set_pads(cell: Any, attrs: dict[str, Any]) -> None:
    """Set the padding of a cell: ``pad`` for left and right, then single sides."""
    # our cells (_BackFill) read these; the Cell stub does not know them
    pads = dict(cell._mtk_pads)
    if "pad" in attrs:
        cell._mtk_pad_em = attrs["pad"]
        pads.pop("left", None)
        pads.pop("right", None)
    pads |= {PAD_SIDES[key]: attrs[key] for key in PAD_SIDES.keys() & attrs.keys()}
    # None takes the padding of a side back
    cell._mtk_pads = {side: em for side, em in pads.items() if em is not None}
    cell.stale = True


def _apply_plottable(
    backend: PlottableBackend,
    sel: Selection,
    cell_props: dict[str, Any],
    text_props: dict[str, Any],
    row_props: dict[str, Any],
) -> None:
    given = cell_props.keys() | text_props.keys() | row_props.keys()
    refused = sorted(PLOTTABLE_REFUSED & given)
    if refused:
        msg = (
            f"cannot set {', '.join(refused)} on a plottable table: plottable "
            "places its own cells; set this with plottable's ColumnDefinition"
        )
        raise NotImplementedError(msg)
    if isinstance(text_props.get("text"), list | tuple):
        msg = "a text with parts needs a table drawn by mtk.table, not plottable"
        raise NotImplementedError(msg)
    for row, col in sel.positions:
        cell = backend.cell(row, col)
        if cell_props:
            cell.rectangle_patch.set(**cell_props)
        text = getattr(cell, "text", None)
        if text_props and text is not None:
            text.set(**text_props)


def _warn_auto_fontsize(table: Table) -> None:
    if table._fontsize_warned or not getattr(table.artist, "_autoFontsize", False):
        return
    table._fontsize_warned = True
    msg = (
        "the table sizes its font automatically, which overwrites a cell's font "
        "size at each draw; pass fontsize= to mtk.table for a fixed size"
    )
    # apply <- Selection.set <- the caller
    warnings.warn(msg, UserWarning, stacklevel=4)


def _warn_hidden_edges(sel: Selection, cell_props: dict[str, Any]) -> None:
    """Warn if an edge property draws nothing, since no cell has a visible edge."""
    width, color = cell_props.get("linewidth"), cell_props.get("edgecolor")
    if width == 0 or (isinstance(color, str) and color.lower() == "none"):
        return
    table = sel.get_table()
    if not sel.positions or isinstance(table.backend, PlottableBackend):
        return
    if any(table.backend.cell(*position).visible_edges for position in sel.positions):
        return
    keys = ", ".join(sorted(EDGE_KEYS & cell_props.keys()))
    msg = (
        f"{keys} draws nothing: the edges of these cells are hidden, as a header "
        'style does; also pass visible_edges="closed" to show them, or use '
        "outline() for a border around the selection"
    )
    # apply <- Selection.set <- the caller
    warnings.warn(msg, UserWarning, stacklevel=4)


class SpanText:
    """A text over several cells that counts as the text of each of them.

    At each layout it takes the font size of its first cell (unless a font size
    was set on it) and places itself by its own alignment: left and right at the
    padding of the first and last cell, top and bottom `VPAD_EM` from the edge,
    as a cell text.

    Parameters
    ----------
    table : Table
        Table the text belongs to.
    text : matplotlib.text.Text
        The text artist, already in the axes.
    sel : Selection
        Cells the text covers.
    """

    def __init__(self, table: Table, text: Text, sel: Selection) -> None:
        self.text = text
        self.positions = sel.positions
        self.fontsize_set = False
        rows, cols = sel.rows, sel.cols
        backend = table.backend
        self._first = backend.cell(rows[0], cols[0])
        self._last = backend.cell(rows[0], cols[-1])
        block = slice(rows[0], rows[-1] + 1)
        self._anchors = {
            "left": table.cells[block, cols[0]],
            "right": table.cells[block, cols[-1]],
            "center": sel,
        }
        self._state: tuple | None = None
        for position in sel.positions:
            table._span_texts.setdefault(position, []).append(self)
        sizes = getattr(backend, "sizes", None)
        if sizes is not None and len(rows) == 1:
            # its lines count for the height of its row
            sizes.span_texts.setdefault(rows[0], []).append((text, tuple(cols)))
        elif sizes is not None:
            sizes.block_texts.append((text, tuple(rows), tuple(cols)))
        backend.on_layout(self.update)
        self.update()

    def set(self, props: dict[str, Any]) -> None:
        """Set text properties and place the text again."""
        if "fontsize" in props:
            self.fontsize_set = True
        self.text.set(**props)
        self.update()

    def update(self) -> None:
        """Follow the first cell's font size and place the text by its alignment."""
        text = self.text
        if not self.fontsize_set:
            size = self._first.get_fontsize()
            if text.get_fontsize() != size:
                text.set_fontsize(size)
        ha, va = text.get_horizontalalignment(), text.get_verticalalignment()
        cell = {"left": self._first, "right": self._last}.get(ha)
        fig = get_figure(text)
        # the cell's padding in display units, as inches for the translation
        pad = _pad_px(cell, ha) / fig.dpi if cell is not None else 0.0
        if cell is None and hasattr(self._first, "_mtk_centre_shift"):
            pad = cast(Any, self._first)._mtk_centre_shift() / fig.dpi
        # Text.get_fontsize returns points; the stub also allows a str
        fontsize = cast(float, text.get_fontsize())
        ends = getattr(self._first, "_mtk_pads", {})
        lift = {
            "top": -ends.get("top", VPAD_EM),
            "bottom": ends.get("bottom", VPAD_EM),
        }.get(va, _sizes.get_rise(self._first, text))
        state = (ha, va, pad, lift, fontsize)
        if state == self._state:
            return
        self._state = state
        x = {"left": 0.0, "right": 1.0}.get(ha, 0.5)
        dx = -pad if ha == "right" else pad
        y = {"top": 1.0, "bottom": 0.0}.get(va, 0.5)
        transform = self._anchors.get(ha, self._anchors["center"]).transform
        dy = lift * fontsize / 72
        if dx or dy:
            transform = transform + ScaledTranslation(dx, dy, fig.dpi_scale_trans)
        text.set_position((x, y))
        text.set_transform(transform)


def _pad_px(cell: Any, side: str) -> float:
    """Return a cell's text padding at the left or the right, in display units."""
    pad_px = getattr(cell, "_mtk_pad_px", None)
    if pad_px is not None:
        return pad_px(side)
    return cell.PAD * cell.get_window_extent().width


__all__: Sequence[str] = []
