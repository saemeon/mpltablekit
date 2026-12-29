"""Row heights and column widths kept in em, laid out at each draw.

An em is the table's base font size: the ``fontsize`` given to `table`, else the
back end's default. It does not follow the auto font size, which depends on the
widths. `layout` turns the sizes into cell sizes before matplotlib positions the
cells; with a ``bbox`` it then scales them to fill the box.
"""

from __future__ import annotations

import dataclasses
import warnings
from collections.abc import Sequence
from typing import Any, cast

import mplfigurekit as mfk
from matplotlib.text import Text

#: Height of a row with one line of text, in em.
ROW_EM = 1.2
#: Space between a top- or bottom-aligned text and the cell edge, in em; also
#: the space a rotated or wrapped text keeps above and below.
VPAD_EM = 0.25
#: Which columns can take the width that is left over (`Sizes.spare_width`).
SPARE_WIDTHS = ("columns", "labels", "wrapped")


@dataclasses.dataclass
class Sizes:
    """Sizes of one table, in em, and its sizes as last drawn.

    One plain record per table (``Table._sizes``), which an export can read.

    Attributes
    ----------
    fontsize : float
        Base font size, in points: one em.
    label_cols : tuple of int
        Drawn row-label columns. Without a set width they fit their texts.
    rows : dict
        Drawn row -> its least height, a multiple of the base row height.
    cols : dict
        Drawn column -> its width, in em.
    label_space : float
        Extra width of the last fitted label column, in em.
    empty_cols : tuple of int
        Drawn empty columns.
    min_col_width : float
        Least width of a data column, in em, as far as there is room. Not read
        for "columns", which makes the narrowest column as wide as it can be.
    spare_width : tuple of {"columns", "labels", "wrapped"}
        Which columns get the width that is left over, as in `table`: the first
        kind that the table has.
    spans : list
        Header labels over several columns: drawn row, first and last drawn
        column, and the text over them (None for the text of the first cell).
        Only "labels" and "wrapped" read them: the columns together make room
        for the label.
    names : dict
        Drawn column -> its name in warnings, e.g. the data column label.
    overflow : str or None
        Why the columns of the last layout do not fit the box; None if they fit.
        `warn_overflow` warns with it when the figure is saved or shown.
    indent : float or None
        Indent step of the row style, in em of the label font size; None without
        a row style.
    span_texts : dict
        Drawn row -> texts over several cells of that row, each with its drawn
        columns; their lines count for the height of the row.
    block_texts : list
        Texts over cells of several rows, each with its drawn rows and columns.
        One in a single column counts for the width of the column, and each for
        the height of its rows together.
    content : dict
        Drawn cell ``(row, col)`` -> the content layers on it (layers in the
        layout), in the order added. Their requests count for the sizes, and the
        cell text is hidden.
    decimals : list
        Groups of texts aligned on their decimal marks (`_decimals.Group`),
        measured at each layout.
    rows_px, cols_px : list of float
        Row heights and column widths of the last layout, in pixels, before a
        ``bbox`` scales them or an alignment places the cells.
    rows_pt, cols_pt : list of float
        Row heights and column widths as last drawn, in points, after all
        placement.
    box : tuple of float or None
        Table box as last drawn, ``(x0, y0, x1, y1)`` in figure fractions.
    """

    fontsize: float
    label_cols: tuple[int, ...] = ()
    rows: dict[int, float] = dataclasses.field(default_factory=dict)
    cols: dict[int, float] = dataclasses.field(default_factory=dict)
    label_space: float = 0.0
    empty_cols: tuple[int, ...] = ()
    min_col_width: float = 0.0
    spare_width: tuple[str, ...] = ("columns",)
    spans: list[tuple[int, int, int, Any]] = dataclasses.field(default_factory=list)
    names: dict[int, str] = dataclasses.field(default_factory=dict)
    overflow: str | None = None
    indent: float | None = None
    span_texts: dict[int, list[tuple[Any, tuple[int, ...]]]] = dataclasses.field(
        default_factory=dict
    )
    block_texts: list[tuple[Any, tuple[int, ...], tuple[int, ...]]] = dataclasses.field(
        default_factory=list
    )
    content: dict[tuple[int, int], list[Any]] = dataclasses.field(default_factory=dict)
    decimals: list[Any] = dataclasses.field(default_factory=list)
    rows_px: list[float] = dataclasses.field(default_factory=list)
    cols_px: list[float] = dataclasses.field(default_factory=list)
    rows_pt: list[float] = dataclasses.field(default_factory=list)
    cols_pt: list[float] = dataclasses.field(default_factory=list)
    box: tuple[float, float, float, float] | None = None


def of(t: Any) -> Sizes:
    """Return the sizes of a `Table`; raise if its back end places its own cells."""
    sizes = getattr(t.backend, "sizes", None)
    if sizes is None:
        msg = f"{type(t.backend).__name__} places its own cells; it has no sizes"
        raise NotImplementedError(msg)
    return sizes


def layout(table: Any, renderer) -> None:
    """Set the cell sizes of a matplotlib or blume table from its `Sizes`.

    Widths: a set width stays; label columns fit their texts (plus the label
    space). With a fixed font size the other columns get at least the width
    their texts need and share the rest of the box width (`share_width`); if
    they need more than the box, each keeps its need and a warning says so. With
    the auto font size they share the rest equally and the font shrinks to fit;
    in a table with a turned or wrapped text they share it by their needs.
    With another `Sizes.spare_width`, `_content_widths` replaces these rules.
    Heights: the base row height times a set factor; a row with a text of
    several lines, or a rotated one, is at least as high as that text needs.

    A text that wraps (or is cut) at its cell asks for its longest word only; its
    label column shares the rest as the data columns do. Its lines break at the
    width laid out here.

    Content layers count next to the cell texts: a layer on one column asks for
    a width (`Layer.get_required_width`), then a layer on one row asks for a
    height for the width of its cells (`Layer.get_required_height`).
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    ax = table.axes
    if sizes is None or ax is None or not ax.bbox.width or not ax.bbox.height:
        return
    cells = table.get_celld()
    n_rows = 1 + max(row for row, _ in cells)
    n_cols = 1 + max(col for _, col in cells)
    em = renderer.points_to_pixels(sizes.fontsize)
    auto = table._autoFontsize
    if auto:
        # the auto font size only shrinks: start each layout from the base size
        for cell in cells.values():
            cell.set_fontsize(sizes.fontsize)

    for group in sizes.decimals:
        group.update(renderer)

    content = _content_layers(sizes)
    asked: dict[int, float] = {}
    for layer in content:
        layer_cols = layer.selection.cols
        if len(layer_cols) == 1:
            width = layer.get_required_width(renderer)
            asked[layer_cols[0]] = max(asked.get(layer_cols[0], 0.0), width)

    for text, rows, cols in sizes.block_texts:
        if len(cols) == 1 and text.get_text() and text.get_visible():
            extent = text.get_window_extent(renderer).width
            width = cells[rows[0], cols[0]]._mtk_padded(extent)
            asked[cols[0]] = max(asked.get(cols[0], 0.0), width)

    def need(col: int) -> float:
        return max(required_width(cells, col, n_rows, renderer), asked.get(col, 0.0))

    widths: dict[int, float] = {}
    for col in range(n_cols):
        if col in sizes.cols:
            widths[col] = sizes.cols[col] * em
        elif col in sizes.label_cols and not _wraps(cells, col, n_rows):
            space = sizes.label_space * em if col == sizes.label_cols[-1] else 0.0
            widths[col] = need(col) + space
            if auto:
                # the auto font size compares in other units: leave room to round
                widths[col] += 1e-6 * em
    sizes.overflow = None
    box = _box_width(table) * ax.bbox.width
    by_content = _content_widths(sizes, cells, asked, box, em, renderer, auto)
    if by_content is not None:
        widths = by_content
    rest = [col for col in range(n_cols) if col not in widths]
    if rest:
        free = box - sum(widths.values())
        if auto and _any_fitted(cells):
            # a turned or wrapped text is there to save width: give each column
            # what it needs, and shrink the font only if that is too much
            needs = {col: need(col) for col in rest}
            asked_width = sum(needs.values())
            if asked_width <= free:
                widths.update(share_width(needs, free))
            else:
                part = max(free, 0.0) / asked_width
                widths.update({col: width * part for col, width in needs.items()})
        elif auto:
            # the auto font size shrinks the texts to fit equal shares
            widths.update(dict.fromkeys(rest, max(free, 0.0) / len(rest)))
        else:
            needs = {col: need(col) for col in rest}
            if sum(needs.values()) <= free:
                widths.update(share_width(needs, free))
            else:
                widths.update(needs)
                sizes.overflow = _overflow(sizes, needs, free, em)

    _set_wrap_widths(table, sizes, cells, widths)
    heights = [
        _row_height(sizes, cells, row, n_cols, em, renderer) for row in range(n_rows)
    ]
    for layer in content:
        layer_rows = layer.selection.rows
        if len(layer_rows) == 1:
            width = sum(widths[col] for col in layer.selection.cols)
            asked_height = layer.get_required_height(renderer, width)
            if asked_height:
                first = cells[layer.selection.positions[0]]
                asked_height += _added_pads(first, renderer)
            heights[layer_rows[0]] = max(heights[layer_rows[0]], asked_height)
    for text, rows, cols in sizes.block_texts:
        first = cells[rows[0], cols[0]]
        lack = _block_height(text, first, renderer) - sum(heights[row] for row in rows)
        if lack > 0:
            for row in rows:
                heights[row] += lack / len(rows)

    for (row, col), cell in cells.items():
        cell.set_width(widths[col] / ax.bbox.width)
        cell.set_height(heights[row] / ax.bbox.height)
    sizes.rows_px = heights
    sizes.cols_px = [widths[col] for col in range(n_cols)]


def _content_widths(
    sizes: Sizes,
    cells: dict,
    asked: dict[int, float],
    box: float,
    em: float,
    renderer: Any,
    auto: bool,
) -> dict[int, float] | None:
    """Return the widths of columns that fit their texts, in pixels.

    For "labels" and "wrapped" in `Sizes.spare_width`: each column gets what its
    texts need; a header label over several columns widens them only if it needs
    more than all of them. The width left over goes, in this order, to data
    columns below `Sizes.min_col_width` and to the empty columns, to wrapped
    texts until they fit on one line, and to the columns that take the rest.

    If the needs exceed the box, each column keeps its need and
    ``sizes.overflow`` says so; with the auto font size (`auto`) the data columns
    shrink instead, and the font with them. None if `layout` shares the width:
    for "columns", or without a column to take the rest.
    """
    n_rows = 1 + max(row for row, _ in cells)
    cols = range(1 + max(col for _, col in cells))
    wrapped = [col for col in cols if _wraps(cells, col, n_rows)]
    takers = {"labels": sizes.label_cols[-1:], "wrapped": wrapped, "columns": cols}
    kind = next((kind for kind in sizes.spare_width if takers[kind]), "columns")
    if kind == "columns":
        return None
    takes = [col for col in takers[kind] if col not in sizes.cols]
    spanning = {(row, first) for row, first, _, text in sizes.spans if text is None}

    def need(col: int, *, full: bool = False) -> float:
        texts = [
            cells[row, col]._mtk_required_width(renderer, full=full)
            for row in range(n_rows)
            if (row, col) not in spanning
        ]
        width = max([*texts, asked.get(col, 0.0)])
        if sizes.label_cols and col == sizes.label_cols[-1]:
            width += sizes.label_space * em
        # the auto font size compares in other units: leave room to round
        return width + 1e-6 * em if auto and width else width

    fixed = {col: width * em for col, width in sizes.cols.items()}
    widths = {col: need(col) for col in cols} | fixed
    for row, first, last, text in sizes.spans:
        cell = cells[row, first]
        if text is None:
            asked_width = cell._mtk_required_width(renderer)
        else:
            # `_backend` imports this module
            from ._backend import text_width

            asked_width = cell._mtk_padded(text_width(text, renderer))
        lack = asked_width - sum(widths[col] for col in range(first, last + 1))
        under = [col for col in range(first, last + 1) if col not in fixed]
        under = [col for col in under if col not in sizes.empty_cols] or under
        for col in under:
            widths[col] += max(lack, 0.0) / len(under)

    data = [col for col in cols if col not in sizes.label_cols]
    shrink = [col for col in data if col not in fixed]
    data = [col for col in data if col not in sizes.empty_cols]
    free = box - sum(widths.values())
    if free < 0:
        needs = {col: widths[col] for col in shrink}
        left = free + sum(needs.values())
        if auto and needs:
            part = max(left, 0.0) / sum(needs.values())
            widths.update({col: width * part for col, width in needs.items()})
        elif needs:
            sizes.overflow = _overflow(sizes, needs, left, em)
        return widths

    loose = [col for col in data if col not in fixed]
    least = dict.fromkeys(loose, sizes.min_col_width * em)
    gaps = [col for col in sizes.empty_cols if col not in fixed]
    if gaps and data:
        # together with the narrow columns, so that a tight table keeps its gaps
        wanted = [max(widths[col], least.get(col, 0.0)) for col in data]
        least |= dict.fromkeys(gaps, sum(wanted) / len(wanted))
    widths = _widened(widths, least, box)
    free = box - sum(widths.values())
    lacks = {
        col: max(need(col, full=True) - widths[col], 0.0)
        for col in wrapped
        if col not in fixed
    }
    if any(lacks.values()):
        part = min(1.0, free / sum(lacks.values()))
        for col, lack in lacks.items():
            widths[col] += part * lack
            free -= part * lack
    for col in takes:
        widths[col] += max(free, 0.0) / len(takes)
    return widths


def _widened(
    widths: dict[int, float], least: dict[int, float], box: float
) -> dict[int, float]:
    """Widen columns to their least widths, or towards them as `box` has room."""
    lacks = {col: least[col] - widths[col] for col in least if widths[col] < least[col]}
    if not lacks:
        return widths
    free = max(box - sum(widths.values()), 0.0)
    part = min(1.0, free / sum(lacks.values()))
    return widths | {col: widths[col] + part * lack for col, lack in lacks.items()}


def refit_rows(table: Any, renderer) -> bool:
    """Fit the rows of turned and wrapped texts again, after the font has shrunk.

    Return whether a height changed, so the cells need new positions.
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    if sizes is None or not sizes.rows_px or table._bbox is not None:
        return False
    cells = table.get_celld()
    n_cols = len(sizes.cols_px)
    em = renderer.points_to_pixels(sizes.fontsize)
    content = {row for row, _ in sizes.content}
    # the rows beside a text over them stay as high as laid out for it
    content |= {row for _, rows, _ in sizes.block_texts for row in rows}
    changed = False
    for row in range(len(sizes.rows_px)):
        texts = [cells[row, col].get_text() for col in range(n_cols)]
        texts += [text for text, _ in sizes.span_texts.get(row, [])]
        if row in content or not any(_is_fitted(text) for text in texts):
            continue
        height = _row_height(sizes, cells, row, n_cols, em, renderer)
        if height < sizes.rows_px[row]:
            sizes.rows_px[row] = height
            for col in range(n_cols):
                cells[row, col].set_height(height / table.axes.bbox.height)
            changed = True
    return changed


def _row_height(
    sizes: Sizes, cells: dict, row: int, n_cols: int, em: float, renderer
) -> float:
    """Return the height of a drawn row, in pixels, without its content layers."""
    base = ROW_EM * em
    texts = [(cells[row, col].get_text(), cells[row, col]) for col in range(n_cols)]
    texts += [(text, cells[row, on[0]]) for text, on in sizes.span_texts.get(row, [])]
    extra = max((extra_height(*each, renderer) for each in texts), default=0.0)
    height = sizes.rows.get(row, 1.0) * base
    if extra:
        height = max(height, base + extra)
    return height


def _block_height(text: Any, cell: Any, renderer) -> float:
    """Return the height a text over several rows needs, in pixels."""
    if not text.get_text() or not text.get_visible():
        return 0.0
    pads = sum(cell._mtk_pads.get(side, VPAD_EM) for side in ("top", "bottom"))
    space = renderer.points_to_pixels(pads * float(text.get_fontsize()))
    return text.get_window_extent(renderer).height + space


def _is_fitted(text: Any) -> bool:
    """Return whether a text is turned, wraps or is cut at its cell."""
    shown = bool(text.get_text()) and text.get_visible()
    return shown and (bool(text.get_rotation()) or text.fits_cell())


def _any_fitted(cells: dict) -> bool:
    return any(_is_fitted(cell.get_text()) for cell in cells.values())


def _wraps(cells: dict, col: int, n_rows: int) -> bool:
    """Return whether a text of a drawn column breaks at the column width."""
    return any(cells[row, col].get_text().fits_cell() for row in range(n_rows))


def _set_wrap_widths(
    table: Any, sizes: Sizes, cells: dict, widths: dict[int, float]
) -> None:
    """Tell each text that wraps the free width of its cells, in pixels."""
    # a bbox scales the columns to its width after this layout
    scale = 1.0
    if table._bbox is not None and sum(widths.values()):
        scale = _box_width(table) * table.axes.bbox.width / sum(widths.values())
    for (_, col), cell in cells.items():
        text = cell.get_text()
        if text.fits_cell():
            free = cell._mtk_unpadded(widths[col] * scale) - cell._mtk_shift()
            text.wrap_width = max(free, 0.0)
    for row, texts in sizes.span_texts.items():
        for text, cols in texts:
            if text.fits_cell():
                width = sum(widths[col] for col in cols) * scale
                text.wrap_width = max(cells[row, cols[0]]._mtk_unpadded(width), 0.0)


def _content_layers(sizes: Sizes) -> list[Any]:
    """Return the content layers of a table, each once, in the order added."""
    found: dict[int, Any] = {}
    for layers in sizes.content.values():
        for layer in layers:
            found.setdefault(id(layer), layer)
    return list(found.values())


def required_width(cells: dict, col: int, n_rows: int, renderer) -> float:
    """Return the width the texts of a drawn column need, in display units."""
    widths = [
        cells[row, col]._mtk_required_width(renderer)
        for row in range(n_rows)
        if (row, col) in cells
    ]
    return max(widths, default=0.0)


def share_width(needs: dict[int, float], free: float) -> dict[int, float]:
    """Share a width among columns, each at least its need.

    Columns that need more than an equal share get their need; the others share
    what is left equally. With needs that fit in `free`, the widths sum to `free`.

    Parameters
    ----------
    needs : dict
        Column -> the width its texts need.
    free : float
        Width to share, in the unit of `needs`.
    """
    widths: dict[int, float] = {}
    left = dict(needs)
    while left:
        share = (free - sum(widths.values())) / len(left)
        wide = {col: width for col, width in left.items() if width > share}
        if not wide:
            widths.update(dict.fromkeys(left, share))
            break
        widths.update(wide)
        for col in wide:
            del left[col]
    return widths


def align_decimals(table: Any, renderer: Any) -> None:
    """Measure the decimal alignment of a table again, at the drawn font sizes."""
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    for group in sizes.decimals if sizes is not None else ():
        group.update(renderer)


def warn_overflow(table: Any) -> None:
    """Warn if the columns of a table's last layout do not fit its box.

    Run at a draw, not at each layout: a layout for a tight layout may see an
    axes that is narrower than the one drawn. It warns only when the figure is
    saved (also for a notebook) or drawn in a window: any other draw may only
    measure, before the figure gets its size.
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    fig = table.get_figure(root=True)
    if sizes is None or not sizes.overflow or fig is None:
        return
    canvas = fig.canvas
    in_window = canvas.manager is not None and canvas.required_interactive_framework
    if canvas.is_saving() or in_window:
        warnings.warn(sizes.overflow, UserWarning, stacklevel=2)


def _overflow(sizes: Sizes, needs: dict[int, float], free: float, em: float) -> str:
    # name the columns that need more than an equal share of the free width
    share = max(free, 0.0) / len(needs)
    wide = [col for col, width in needs.items() if width > share] or list(needs)
    names = ", ".join(sizes.names.get(col, f"column {col}") for col in wide)
    msg = (
        f"the table does not fit its box: its columns need "
        f"{sum(needs.values()) / em:.1f} em, {max(free, 0.0) / em:.1f} em is free "
        f"(widest: {names}); texts may overlap. Use a smaller fontsize, a wider "
        "bbox or axes, shorter texts, or set(wrap=True) on the long ones"
    )
    return msg


def record(table: Any, renderer) -> None:
    """Record the drawn row heights, column widths and box of a table.

    Run after every placement of the cells (a ``bbox``, an alignment).
    """
    sizes: Sizes | None = getattr(table, "_mtk_sizes", None)
    fig = table.get_figure(root=True)
    if sizes is None or fig is None or not sizes.rows_px:
        return
    cells = table.get_celld()
    n_rows, n_cols = len(sizes.rows_px), len(sizes.cols_px)
    extents = {key: cell.get_window_extent(renderer) for key, cell in cells.items()}
    to_pt = 72 / fig.dpi
    sizes.rows_pt = [extents[row, 0].height * to_pt for row in range(n_rows)]
    sizes.cols_pt = [extents[0, col].width * to_pt for col in range(n_cols)]
    x0 = min(e.x0 for e in extents.values())
    y0 = min(e.y0 for e in extents.values())
    x1 = max(e.x1 for e in extents.values())
    y1 = max(e.y1 for e in extents.values())
    (fx0, fy0), (fx1, fy1) = fig.transFigure.inverted().transform([(x0, y0), (x1, y1)])
    sizes.box = (float(fx0), float(fy0), float(fx1), float(fy1))


def has_parts(text: Text) -> bool:
    """Return whether a text has parts with looks of their own."""
    return isinstance(text, mfk.RichText) and any(look for _, look in text.get_parts())


def get_end_pads(cell: Any, text: Text) -> tuple[float, float]:
    """Return the space above and below a text in its cell, in em of its font.

    Set by ``pad_top`` and ``pad_bottom``. Else `VPAD_EM` for a rotated or wrapped
    text, and what a row leaves a line for the others.
    """
    fitted = bool(text.get_rotation()) or text.get_wrap()
    own = VPAD_EM if fitted else (ROW_EM - 1) / 2
    pads = getattr(cell, "_mtk_pads", {})
    return pads.get("top", own), pads.get("bottom", own)


def get_rise(cell: Any, text: Text) -> float:
    """Return how far unequal end pads move a centred text up, in em."""
    top, bottom = get_end_pads(cell, text)
    return (bottom - top) / 2


def _has_end_pads(cell: Any) -> bool:
    return bool(getattr(cell, "_mtk_pads", {}).keys() & {"top", "bottom"})


def _added_pads(cell: Any, renderer) -> float:
    """Return the height that set end pads add to a row of one line, in pixels."""
    if not _has_end_pads(cell):
        return 0.0
    pads = sum(get_end_pads(cell, cell.get_text()))
    return renderer.points_to_pixels((pads + 1 - ROW_EM) * float(cell.get_fontsize()))


def extra_height(text: Text, cell: Any, renderer) -> float:
    """Return how much more height a text needs than a text of one line.

    In pixels, for a text of several lines, a rotated one, or one in a cell with a
    set pad above or below; 0 for the others and for a hidden text. `cell` is None
    for a text that is not in a cell.
    """
    rotated = bool(text.get_rotation())
    # the lines as drawn: a text that wraps has more than its string
    wraps = text.get_wrap()
    if has_parts(text) and text.get_text():
        # matplotlib knows only the letters of such a text
        shown = cast(mfk.RichText, text).get_lines(renderer)
        lines = "\n".join("".join(part for part, _ in line.parts) for line in shown)
        one = shown[0].box.height
        if rotated:
            # the box stands around the turned line
            level = mfk.RichText()
            level.update_from(text)
            level.set(rotation=0, wrap=False, text=list(shown[0].parts))
            level.set_figure(cast(Any, text.get_figure(root=True)))
            one = level.get_window_extent(renderer).height
    else:
        lines = text._get_wrapped_text() if wraps else text.get_text()  # ty: ignore[unresolved-attribute]
        one = None
    padded = _has_end_pads(cell)
    if not lines or not text.get_visible():
        return 0.0
    if not (rotated or "\n" in lines or padded):
        return 0.0
    fig = text.get_figure(root=True)
    if fig is None:
        return 0.0
    if one is None:
        first = Text()
        first.update_from(text)
        first.set_rotation(0)
        first.set_wrap(False)
        first.set_figure(fig)
        first.set_text(lines.split("\n", 1)[0] or " ")
        one = first.get_window_extent(renderer).height
    extra = text.get_window_extent(renderer).height - one
    if rotated or wraps or padded:
        # the base row holds a line and some space above and below it
        pads = sum(get_end_pads(cell, text))
        fontsize = float(text.get_fontsize())
        extra += renderer.points_to_pixels((pads + 1 - ROW_EM) * fontsize)
    return max(extra, 0.0)


def _box_width(table: Any) -> float:
    # the table fills its bbox, else the axes width
    bbox = table._bbox
    if bbox is None:
        return 1.0
    return bbox.width if hasattr(bbox, "width") else bbox[2]


__all__: Sequence[str] = []
