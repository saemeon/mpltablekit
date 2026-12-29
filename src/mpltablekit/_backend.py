"""Back ends: build a table artist from a spec and say where each drawn cell is.

A back end holds one table artist. Drawn positions are ``(row, col)``, row 0 at the
top, as in `TableSpec`.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Protocol, cast

import numpy as np
from matplotlib import colors as mcolors
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.path import Path
from matplotlib.table import Cell
from matplotlib.table import Table as _MplTableBase
from matplotlib.transforms import Bbox, IdentityTransform, Transform

from . import _hooks, _sizes
from ._select.spec import Region, TableSpec

__all__ = [
    "CONTENT_ZORDER",
    "FILL_ZORDER",
    "HEADER_RULE_ZORDER",
    "LABEL_PAD_EM",
    "OUTLINE_ZORDER",
    "SPAN_ZORDER",
    "TABLE_ZORDER",
    "TEXT_ZORDER",
    "VPAD_EM",
    "Backend",
    "BlumeBackend",
    "MatplotlibBackend",
    "PlottableBackend",
]

# Drawing-order bands, public. A patch (zorder 1) or line (2) placed on a
# selection without a zorder sits between the cell fills and the cell texts; a
# text (3) sits above both.
FILL_ZORDER = 0.5
TABLE_ZORDER = 2.5
# Content layers (layers in the layout, which hide the cell text): above the
# cell edges and texts, below a span, which covers them as it covers cell texts.
CONTENT_ZORDER = TABLE_ZORDER + 0.01
# A span covers the cell texts below it but not the header rules.
SPAN_ZORDER = TABLE_ZORDER + 0.05
# Rules, boxes and lines of a header or row style: above the cell edges and spans.
HEADER_RULE_ZORDER = TABLE_ZORDER + 0.1
# A layer that draws only an edge (an outline, a rule) sits above the cell edges,
# the spans and the header rules, so a coloured edge shows over a black border;
# a text layer stays above it.
OUTLINE_ZORDER = TABLE_ZORDER + 0.2
# matplotlib's default for a text.
TEXT_ZORDER = 3
VPAD_EM = _sizes.VPAD_EM
#: Horizontal text padding of a label cell, in em; a fraction of the cell width
#: (matplotlib's ``Cell.PAD``) would grow with the fitted label.
LABEL_PAD_EM = 0.5


def get_axes(artist: Artist) -> Axes:
    """Return the axes of an artist; raise if it is in none."""
    ax = artist.axes
    if not isinstance(ax, Axes):
        msg = f"{type(artist).__name__} is not in an axes"
        raise ValueError(msg)
    return ax


def get_figure(artist: Artist) -> Figure:
    """Return the root figure of an artist; raise if it is in none."""
    fig = artist.get_figure(root=True)
    if fig is None:
        msg = f"{type(artist).__name__} is not in a figure"
        raise ValueError(msg)
    return fig


def _align_vertically(cell: Any, renderer) -> None:
    """Move a cell's text to the top or the bottom of the cell, by its ``va``.

    matplotlib's cell centres its text at each draw, whatever its ``va``; a top
    or bottom text keeps `VPAD_EM` of its font size from the edge. A rotated text
    is placed by the box around it, since its baseline is not level. A pad set on
    one of these sides (``pad_top``, ``pad_bottom``) counts instead.
    """
    text = cell.get_text()
    va = text.get_verticalalignment()
    rotated = bool(text.get_rotation()) and bool(text.get_text())
    x, y = text.get_position()
    rise = _sizes.get_rise(cell, text) * renderer.points_to_pixels(text.get_fontsize())
    if va not in ("top", "bottom") and not rotated:
        if rise:
            text.set_position((x, y + rise))
        return
    bbox = cell.get_window_extent(renderer)
    pad_em = cell._mtk_pads.get(va, VPAD_EM)
    pad = renderer.points_to_pixels(pad_em * text.get_fontsize())
    if rotated and text.get_visible():
        drawn = text.get_window_extent(renderer)
        now, target = {
            "top": (drawn.y1, bbox.y1 - pad),
            "bottom": (drawn.y0, bbox.y0 + pad),
        }.get(va, ((drawn.y0 + drawn.y1) / 2, (bbox.y0 + bbox.y1) / 2 + rise))
        text.set_position((x, y + target - now))
        return
    y = bbox.y1 - pad if va == "top" else bbox.y0 + pad
    text.set_position((x, y))


class Backend(Protocol):
    """What the layout core needs from a table artist."""

    @property
    def artist(self) -> Artist:
        """The table artist."""

    def build(
        self, spec: TableSpec, texts: Sequence[Sequence[str]], ax: Axes, **kwargs
    ) -> Artist:
        """Draw a table of ``spec.shape`` with one text per drawn cell."""

    def cell(self, row: int, col: int) -> Cell:
        """Return the artist of a drawn cell."""

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in the coordinates of `transform`."""

    def get_transform(self) -> Transform:
        """Return the transform from cell coordinates to display coordinates."""

    def layout(self, renderer) -> None:
        """Place the cells now and run the layout callbacks."""

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the cells are placed."""


def is_covered(patches: Sequence[Patch]) -> bool:
    """Return whether one of the patches is drawn and opaque."""
    return any(
        patch.get_figure() is not None
        and patch.get_visible()
        and patch.get_fill()
        and patch.get_zorder() > CONTENT_ZORDER
        and mcolors.to_rgba(patch.get_facecolor())[3] == 1
        for patch in patches
    )


# the mixin is placed before a Patch subclass, so super().draw is Patch.draw
_PatchBase = Patch if TYPE_CHECKING else object


class _BackFill(_PatchBase):
    """Mixin for a cell that leaves its fill to the back end.

    ``_mtk_pad_em``, if set, is the horizontal text padding in em of the cell's
    font size; it replaces the back end's padding. ``_mtk_pads`` holds the padding
    set for one side ("left", "right", "top", "bottom"), in em. ``_mtk_covers``
    holds the patches drawn over the cell by `span`; under an opaque one the text
    is not drawn.
    """

    _mtk_pad_em: float | None = None
    _mtk_pads: Mapping[str, float] = MappingProxyType({})
    _mtk_covers: tuple[Patch, ...] = ()

    def draw(self, renderer) -> None:
        # Patch.draw reads the private _facecolor; the public colour stays as set
        face = self._facecolor
        self._facecolor = (0.0, 0.0, 0.0, 0.0)
        text = cast(Cell, self).get_text()
        visible = text._visible  # ty: ignore[unresolved-attribute]
        # a hidden text measures as empty, so hide a covered one at the draw only
        text._visible = visible and not is_covered(self._mtk_covers)  # ty: ignore[unresolved-attribute]
        try:
            super().draw(renderer)
        finally:
            self._facecolor = face
            text._visible = visible  # ty: ignore[unresolved-attribute]

    def _set_text_position(self, renderer) -> None:
        # private in matplotlib, so its stub leaves it out
        super()._set_text_position(renderer)  # ty: ignore[unresolved-attribute]
        cell = cast(Cell, self)
        text = cell.get_text()
        ha = text.get_horizontalalignment()
        x, y = text.get_position()
        if ha not in ("left", "right"):
            text.set_position((x + self._mtk_centre_shift(renderer), y))
        elif self._mtk_side_em(ha) is not None:
            bbox = cell.get_window_extent(renderer)
            pad = self._mtk_pad_px(ha, renderer)
            text.set_position((bbox.x0 + pad if ha == "left" else bbox.x1 - pad, y))
        _align_vertically(self, renderer)

    def _mtk_side_em(self, side: str) -> float | None:
        """Return the padding set for the left or the right, in em; None if not set."""
        return self._mtk_pads.get(side, self._mtk_pad_em)

    def _mtk_centre_shift(self, renderer=None) -> float:
        """Return how far to the right unequal side pads move a centred text, in px."""
        if not self._mtk_pads.keys() & {"left", "right"}:
            return 0.0
        left, right = (self._mtk_pad_px(side, renderer) for side in ("left", "right"))
        return (left - right) / 2

    def _mtk_pad_px(self, side: str, renderer=None) -> float:
        """Return the text padding at the left or the right, in display units."""
        # a mixin of Cell, whose members the Patch base of type checking lacks
        cell = cast(Cell, self)
        em = self._mtk_side_em(side)
        if em is not None:
            return _em_px(cell, em)
        return cell.PAD * cell.get_window_extent(renderer).width

    def get_required_width(self, renderer) -> float:
        """Return the cell width its text needs, in table coordinates.

        The unit of matplotlib's method, which the auto font size compares with
        the cell width. Content layers that follow the cell font size count
        too, so the auto font size shrinks them to fit.
        """
        content, _ = self._mtk_content_extent(renderer)
        if self._mtk_side_em("left") is None and self._mtk_side_em("right") is None:
            required = super().get_required_width(renderer)  # ty: ignore[unresolved-attribute]
            # a text shifted to its decimal mark needs the shift too
            required += self._mtk_to_table(self._mtk_shift())
            if not content:
                return required
            return max(required, self._mtk_to_table(content))
        width = max(self._mtk_required_width(renderer), content)
        return self._mtk_to_table(width)

    def _mtk_to_table(self, width: float) -> float:
        """Return a width in display units in table coordinates."""
        cell = cast(Cell, self)
        (x0, _), (x1, _) = (
            cell.get_data_transform().inverted().transform([(0.0, 0.0), (width, 0.0)])
        )
        return float(x1 - x0)

    def _mtk_content_extent(self, renderer) -> tuple[float, float]:
        """Return the size the content layers that follow the font size need.

        In display units: the cell width (padding included) and the content
        height, the largest over the cell's content layers in one column; (0, 0)
        without such layers.
        """
        width = height = 0.0
        for layer in getattr(self, "_mtk_content", ()):
            extent = layer._mtk_font_extent(renderer)
            if extent is not None and len(layer.selection.cols) == 1:
                width = max(width, extent[0])
                height = max(height, extent[1])
        return width, height

    def _mtk_required_width(self, renderer, *, full: bool = False) -> float:
        """Return the cell width its text needs, in display units; 0 if no text.

        A text that wraps needs its longest word, or with `full` its whole lines.
        """
        cell = cast(Cell, self)
        text = cell.get_text()
        if not text.get_text():
            return 0.0
        width = text_width(text, renderer, full=full)
        return self._mtk_padded(width + self._mtk_shift())

    def _mtk_shift(self) -> float:
        """Return how far an indent or a decimal alignment moves the text, in px."""
        # a translation in the text's transform, the identity otherwise
        text = cast(Cell, self).get_text()
        return abs(float(text.get_transform().transform((0, 0))[0]))

    def _mtk_padded(self, width: float) -> float:
        """Return the cell width that content of `width` needs, padding included.

        In display units, as `width`.
        """
        cell = cast(Cell, self)
        sides = self._mtk_side_em("left"), self._mtk_side_em("right")
        given = [em for em in sides if em is not None]
        # a side without a set padding takes a fraction of the cell width
        rest = max(1 - (2 - len(given)) * cell.PAD, 0.1)
        return (width + sum(_em_px(cell, em) for em in given)) / rest

    def _mtk_unpadded(self, width: float) -> float:
        """Return the width a cell of `width` leaves for its text; may be negative."""
        # the padding is a fixed length plus a share of the width
        fixed = self._mtk_padded(0.0)
        return (width - fixed) / (self._mtk_padded(1.0) - fixed)


def text_width(text: Any, renderer, *, full: bool = False) -> float:
    """Return the width a cell text asks for: its longest word if it wraps.

    With `full`, a text that wraps asks for the width of its unbroken lines.
    """
    if text.fits_cell():
        return text.full_width(renderer) if full else text.least_width(renderer)
    return text.get_window_extent(renderer).width


def _column_names(spec: Any) -> dict[int, str]:
    """Return drawn data column -> its label, quoted, for warnings."""
    names = {}
    for col, track in enumerate(spec.drawn_cols):
        if track.region == Region.BODY:
            label = spec.columns[track.pos]
            parts = label if isinstance(label, tuple) else (label,)
            text = " / ".join(str(part) for part in parts).replace("\n", " ")
            names[col] = repr(text)
    return names


def _em_px(cell: Any, em: float) -> float:
    """Return `em` of a cell's font size in display units."""
    return em * cell.get_fontsize() * get_figure(cell).dpi / 72


class _BackFillCell(_BackFill, Cell):
    """A matplotlib cell that leaves its fill to the back end."""


class _HookedTable(_MplTableBase):
    """A matplotlib table that runs its layout callbacks and leaves fills out."""

    _mtk_runs_hooks = True
    _mtk_sizes: _sizes.Sizes

    def add_cell(self, row: int, col: int, *args, **kwargs) -> Cell:
        cell = _BackFillCell((0, 0), *args, visible_edges=self.edges, **kwargs)
        self[row, col] = cell
        return cell

    def set_fontsize(self, size: float) -> None:
        """Set the font size of every cell, in points; it is also the em of sizes."""
        super().set_fontsize(size)
        sizes = getattr(self, "_mtk_sizes", None)
        if sizes is not None:
            sizes.fontsize = size

    def _update_positions(self, renderer) -> None:
        _sizes.layout(self, renderer)
        # private in matplotlib, so its stub leaves it out
        super()._update_positions(renderer)  # ty: ignore[unresolved-attribute]
        if self._autoFontsize:  # ty: ignore[unresolved-attribute]
            if _sizes.refit_rows(self, renderer):
                super()._update_positions(renderer)  # ty: ignore[unresolved-attribute]
            # the font shrank after the layout, and hinted glyphs do not scale
            _sizes.align_decimals(self, renderer)
        _hooks.run_hooks(self)
        _sizes.record(self, renderer)

    def draw(self, renderer) -> None:
        super().draw(renderer)
        _sizes.warn_overflow(self)


class _CellFills(Artist):
    """Draw the fills of a table's cells, as a layer behind the table."""

    def __init__(self, table: _MplTableBase) -> None:
        super().__init__()
        self._table = table
        self.set_zorder(FILL_ZORDER)
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        if not (self.get_visible() and self._table.get_visible()):
            return
        cells = self._table.get_celld()
        renderer.open_group("table_fills", gid=self.get_gid())
        for key in sorted(cells):
            cell = cells[key]
            face = cell.get_facecolor()
            alpha = mcolors.to_rgba(face)[3]
            if not cell.get_visible() or not cell.get_fill() or alpha == 0:
                continue
            gc = renderer.new_gc()
            gc.set_linewidth(0)
            gc.set_antialiased(cell.get_antialiased())
            gc.set_snap(cell.get_snap())
            # a patch's transform maps its unit rectangle to display coordinates
            unit = Path.unit_rectangle()
            corners = cell.get_transform().transform(unit.vertices)
            # neighbours give their common edge with a floating-point error, and
            # snapping would take 0.5 and 0.49999 to different pixels
            box = Path(np.round(corners, 6), unit.codes)
            renderer.draw_path(gc, box, IdentityTransform(), face)
            gc.restore()
        renderer.close_group("table_fills")
        self.stale = False


class MatplotlibBackend:
    """Back end for matplotlib's `Table`.

    The cell fills are drawn by a separate artist at `FILL_ZORDER`, the cell edges
    and texts by the table at `TABLE_ZORDER`, so a layer can sit between a cell's
    fill and its text.
    """

    #: Default text padding of the label cells, in em; None keeps the cell's own.
    _label_pad_em: float | None = LABEL_PAD_EM

    def __init__(self) -> None:
        self._artist: _HookedTable | None = None
        self.fills: _CellFills | None = None

    @property
    def artist(self) -> _HookedTable:
        """The table artist; `build` makes it."""
        if self._artist is None:
            raise ValueError("the table is not built yet: call build first")
        return self._artist

    def _table_class(self) -> type:
        return _HookedTable

    def _add_table(self, ax: Axes, table: _MplTableBase) -> None:
        ax.add_table(table)

    def build(
        self,
        spec: TableSpec,
        texts: Sequence[Sequence[str]],
        ax: Axes,
        *,
        loc: str = "center",
        bbox: Bbox | Sequence[float] | None = None,
        edges: str = "closed",
        cellLoc: str = "right",  # noqa: N803 (matplotlib's name)
        fontsize: float | None = None,
        **kwargs,
    ) -> _HookedTable:
        """Draw the table in `ax`; other keyword arguments go to `Table`."""
        from . import _celltext  # it imports this module

        n_rows, n_cols = spec.shape
        table = self._table_class()(ax, loc, bbox, **kwargs)
        table.edges = edges
        table.set_zorder(TABLE_ZORDER)
        height = table._approx_text_height()
        for row in range(n_rows):
            for col in range(n_cols):
                table.add_cell(
                    row,
                    col,
                    width=1.0 / n_cols,
                    height=height,
                    text=texts[row][col],
                    facecolor="w",
                    loc=cellLoc,
                )
                _celltext.use(table[row, col].get_text())
                if col < spec.n_label_cols:
                    table[row, col]._mtk_pad_em = self._label_pad_em
        # sizes in em, laid out at each draw
        base = table.FONTSIZE if fontsize is None else fontsize
        table._mtk_sizes = _sizes.Sizes(base, tuple(range(spec.n_label_cols)))
        table._mtk_sizes.names = _column_names(spec)
        table._mtk_sizes.empty_cols = tuple(
            col
            for col, track in enumerate(spec.drawn_cols)
            if track.region is Region.EMPTY
        )
        if fontsize is not None:
            # as with ax.table, a given font size is kept, not shrunk to fit
            table.auto_set_font_size(False)
            table.set_fontsize(fontsize)
        self._add_table(ax, table)
        self._artist = table
        self.fills = _CellFills(table)
        ax.add_artist(self.fills)
        # the layout trigger runs the layout before any layer in the axes draws
        _hooks.on_layout(table, lambda: None)
        return table

    def remove(self) -> None:
        """Remove the table, its fills and its layout trigger from the axes."""
        table = self.artist
        _hooks.remove(table)
        if self.fills is not None:
            self.fills.remove()
            self.fills = None
        table.remove()

    @property
    def sizes(self) -> _sizes.Sizes:
        """Row heights and column widths of the table, laid out at each draw."""
        return self.artist._mtk_sizes

    def cell(self, row: int, col: int) -> Cell:
        """Return the cell at a drawn position."""
        return self.artist[row, col]

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in axes coordinates."""
        cell = self.artist[row, col]
        x, y, w, h = cell.get_x(), cell.get_y(), cell.get_width(), cell.get_height()
        return Bbox.from_bounds(x, y, w, h)

    def get_transform(self) -> Transform:
        """Return the table's transform (the axes coordinates)."""
        return self.artist.get_transform()

    def layout(self, renderer) -> None:
        """Place the cells now and run the layout callbacks."""
        if renderer is None:
            # private in matplotlib, so its stub leaves it out
            renderer = get_figure(self.artist)._get_renderer()  # ty: ignore[unresolved-attribute]
        self.artist._update_positions(renderer)

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the table has placed its cells."""
        _hooks.on_layout(self.artist, func)


@functools.cache
def _blume_classes() -> tuple[type, type]:
    """Return the cell and table classes of the blume back end."""
    try:
        from blume import table as blume_table
    except ImportError as err:
        msg = "backend='blume' needs the blume package: pip install blume"
        raise ImportError(msg) from err

    class _BlumeCell(_BackFill, blume_table.Cell):
        """A blume cell with matplotlib's cell interface, which the styles use.

        blume pads a text by a multiple of the font size and aligns it by ``loc``
        at each draw; here the text's own alignment counts, as in matplotlib. A pad
        in em (``_mtk_pad_em``), else ``PAD`` (a fraction of the cell width),
        replaces blume's pad once set.
        """

        def __init__(self, *args: Any, loc: str | None = None, **kwargs: Any):
            super().__init__(*args, loc=loc, **kwargs)
            self._text.set_horizontalalignment(self._loc)
            self._text.set_verticalalignment("center_baseline")
            self._mtk_pad: float | None = None

        def get_text(self) -> Any:
            """Return the cell's text artist."""
            return self._text

        @property
        def PAD(self) -> float:  # noqa: N802 (matplotlib's name)
            """Space between the text and the edge, as a fraction of the width."""
            if self._mtk_pad is not None:
                return self._mtk_pad
            width = self.get_window_extent().width
            return self._get_horizontal_pad() / width if width else 0.0

        @PAD.setter
        def PAD(self, value: float) -> None:  # noqa: N802
            self._mtk_pad = value
            self.stale = True

        def _get_horizontal_pad(self) -> float:
            # blume adds it twice to the text width
            return (self._mtk_pad_px("left") + self._mtk_pad_px("right")) / 2

        def _mtk_pad_px(self, side: str, renderer=None) -> float:
            em = self._mtk_side_em(side)
            if em is not None:
                return _em_px(self, em)
            if self._mtk_pad is None:
                return super()._get_horizontal_pad()
            return self._mtk_pad * self.get_window_extent().width

        def get_required_dimensions(self, renderer) -> tuple[float, float]:
            """Return the cell width and height its text needs, in table units.

            blume's auto font size compares both with the cell; content layers
            that follow the cell font size count too.
            """
            width, height = super().get_required_dimensions(renderer)
            width += self._mtk_to_table(self._mtk_shift())
            content_width, content_height = self._mtk_content_extent(renderer)
            if not content_width:
                return width, height
            (x0, y0), (x1, y1) = (
                self.get_data_transform()
                .inverted()
                .transform(
                    [(0.0, 0.0), (content_width, content_height * (1 + 2 * self.VPAD))]
                )
            )
            return max(width, float(x1 - x0)), max(height, float(y1 - y0))

        def _mtk_required_width(self, renderer, *, full: bool = False) -> float:
            text = self._text
            if not text.get_text():
                return 0.0
            width = text_width(text, renderer, full=full)
            return self._mtk_padded(width + self._mtk_shift())

        def _mtk_padded(self, width: float) -> float:
            if self._mtk_pad is not None:
                # `PAD` was set: a fraction of the width, as in matplotlib
                return super()._mtk_padded(width)
            return width + self._mtk_pad_px("left") + self._mtk_pad_px("right")

        def _set_text_position(self, renderer) -> None:
            x0, y0, width, height = self.get_window_extent(renderer).bounds
            ha = self._text.get_horizontalalignment()
            x = {
                "left": x0 + self._mtk_pad_px("left"),
                "center": x0 + width / 2 + self._mtk_centre_shift(),
            }.get(ha, x0 + width - self._mtk_pad_px("right"))
            self._text.set_position((x, y0 + height / 2))
            _align_vertically(self, renderer)

    class _BlumeTable(blume_table.Table):
        """A blume table that runs its layout callbacks and leaves fills out."""

        _mtk_runs_hooks = True

        def add_cell(self, row: int, col: int, *args, **kwargs) -> _BlumeCell:
            cell = _BlumeCell((0, 0), *args, visible_edges=self.edges, **kwargs)
            self[row, col] = cell
            return cell

        def _update_positions(self, renderer) -> None:
            _sizes.layout(self, renderer)
            super()._update_positions(renderer)
            if self._autoFontsize and _sizes.refit_rows(self, renderer):
                super()._update_positions(renderer)
            _hooks.run_hooks(self)
            _sizes.record(self, renderer)

        def draw(self, renderer) -> None:
            super().draw(renderer)
            _sizes.warn_overflow(self)

    return _BlumeCell, _BlumeTable


class BlumeBackend(MatplotlibBackend):
    """Back end for blume's `Table`, a fork of matplotlib's.

    It draws as `MatplotlibBackend` does; blume keeps its own auto font size and
    text padding (0.7 times the font size, also on the label cells).
    """

    # blume's pad follows the font size, so it does not grow with a fitted label
    _label_pad_em = None

    def _table_class(self) -> type:
        return _blume_classes()[1]

    def _add_table(self, ax: Axes, table: Artist) -> None:
        # Axes.add_table accepts only matplotlib's Table
        ax.add_artist(table)


class _PlottableLayout(Artist):
    """Run the layout callbacks of a plottable table when its axes draws.

    plottable places its cells once, in data coordinates. Callbacks that fit an
    element in display coordinates (a round box) still need each draw.
    """

    zorder = float("-inf")

    def __init__(self, table: Any) -> None:
        super().__init__()
        self.table = table
        self.callbacks: list[Callable[[], None]] = []
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        for func in self.callbacks:
            func()
        self.stale = False


class PlottableBackend:
    """Back end that wraps a table plottable drew.

    Drawn row 0 is plottable's column-label row, drawn row ``r + 1`` its data row
    ``r``; drawn column 0 is its index column. Column groups are not part of the
    grid.

    Attributes
    ----------
    table : plottable.Table
        The wrapped table.
    artist : matplotlib.artist.Artist
        An empty artist in the table's axes that runs the layout callbacks.
    """

    def __init__(self, table: Any) -> None:
        self.table = table
        # plottable inverts the y axis; TransformedBbox keeps (0, 0) of a
        # selection at its bottom left on screen all the same
        self.artist = _PlottableLayout(table)
        table.ax.add_artist(self.artist)

    def build(self, *args: Any, **kwargs: Any) -> Artist:
        """Fail: a plottable table is wrapped, not built."""
        msg = "plottable tables are wrapped, not built: use Table.wrap"
        raise NotImplementedError(msg)

    def cell(self, row: int, col: int) -> Any:
        """Return plottable's cell at a drawn position."""
        if row == 0:
            return self.table.col_label_row.cells[col]
        return self.table.cells[row - 1, col]

    def bounds(self, row: int, col: int) -> Bbox:
        """Return the bounds of a drawn cell, in data coordinates."""
        cell = self.cell(row, col)
        return Bbox.from_bounds(cell.x, cell.y, cell.width, cell.height)

    def get_transform(self) -> Transform:
        """Return the table's transform (the data coordinates of its axes)."""
        return self.table.ax.transData

    def layout(self, renderer) -> None:
        """Run the layout callbacks; plottable's cells do not move."""
        self.artist.draw(renderer)

    def on_layout(self, func: Callable[[], None]) -> None:
        """Run `func` each time the table's axes draws."""
        self.artist.callbacks.append(func)
