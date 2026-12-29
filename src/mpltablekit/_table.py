"""The table object: a spec, a back end and its artist, with bound selections."""

from __future__ import annotations

import contextlib
import dataclasses
import weakref
from collections.abc import Callable, Hashable, Iterator, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.transforms import Bbox, BboxTransformTo, Transform, TransformedBbox

from . import _content, _sizes, grid
from ._backend import Backend, BlumeBackend, MatplotlibBackend, PlottableBackend
from ._select import keys
from ._select.headers import BreakRule, HeaderLayout, HeaderSpan, HeaderStyle, boxed
from ._select.headers import breaks as _rules
from ._select.keys import Indexer
from ._select.rows import RowLayout, RowStyle
from ._select.spec import Region, TableSpec
from .formatters import _Formatter

if TYPE_CHECKING:
    from ._styles import Parts
    from ._themes import Theme
    from .frame import Frame
    from .layers import Content, Layer, LayerGroup, Pad, TextLayer

__all__ = ["Table", "table"]

#: Which columns can take the width that is left over.
SpareWidth = Literal["columns", "labels", "wrapped"]

#: Break rules of a header that `table` expands, if `breaks` is not given.
DEFAULT_BREAKS: tuple[BreakRule, ...] = (_rules.frequency, _rules.empty_labels)


class Table:
    """A drawn table, with selections bound to it.

    Make it with `table`, or wrap a plottable table with `Table.wrap`. Selections
    (`loc`, `iloc`, `cells`, `rows`, `header`, `labels`, `titles`, `body`) return a
    `Selection` whose ``transform`` follows the drawn cells.

    Attributes
    ----------
    data : pandas.DataFrame
        Data drawn in the body.
    spec : TableSpec
        Structure of the drawn table.
    backend : Backend
        Back end that drew the table.
    artist : matplotlib.artist.Artist
        The table artist. For a wrapped plottable table, an empty artist in its
        axes; the plottable table is ``backend.table``.
    """

    # set by the align_* functions
    _alignment: Callable[[], None]

    def __init__(self, data: pd.DataFrame, spec: TableSpec, backend: Backend) -> None:
        self._layers: LayerGroup | None = None
        self._frame: Frame | None = None
        # what `table` drew the grid from; None for a wrapped table
        self._build: _Build | None = None
        self._parts: Parts | None = None
        # what styled the table first since `table` returned (Selection.set or
        # a layer); the insert verbs need a table that is not styled
        self._styled: str | None = None
        # whether the style function of the theme runs, and the layers it made
        self._in_theme = False
        self._theme_layers: list[Layer] = []
        # the insert verb that last drew the grid again, for stale selections
        self._last_insert: str | None = None
        # height of each empty row a verb inserted, in the order inserted
        self._empty_heights: list[float] = []
        self._set_grid(data, spec, backend)

    def _set_grid(self, data: pd.DataFrame, spec: TableSpec, backend: Backend) -> None:
        """Take a drawn grid: at first, and again after an insert verb."""
        self.data = data
        self.spec = spec
        self.backend = backend
        self.artist = backend.artist
        self._anchors: weakref.WeakValueDictionary[tuple, Bbox] = (
            weakref.WeakValueDictionary()
        )
        # artists of the header and row styles; the layers are in `layers`
        self._style_artists: list[Artist] = []
        # span texts by each drawn cell they cover, for Selection.set
        self._span_texts: dict[tuple[int, int], list[Any]] = {}
        # drawn row -> least height set by Selection.set, in base row heights;
        # the back end's sizes hold it, if it has any
        sizes = getattr(backend, "sizes", None)
        self._row_heights: dict[int, float] = {} if sizes is None else sizes.rows
        # the one size record of the table, for an export; None on plottable
        self._sizes = sizes
        self._fontsize_warned = False
        backend.on_layout(self._update_layout)

    @classmethod
    def wrap(cls, table: Any) -> Table:
        """Wrap a table that plottable drew, for selections and layers.

        Drawn row 0 is the column-label row and drawn column 0 the index column;
        ``loc`` and ``iloc`` select by the keys of ``table.df``. Column groups are
        not part of the grid. Header and row styles do not apply.

        Parameters
        ----------
        table : plottable.Table
            Table to wrap, already drawn.

        Returns
        -------
        Table
            The wrapped table.
        """
        if not hasattr(table, "col_label_row") or not hasattr(table, "df"):
            msg = f"cannot wrap {type(table).__name__}: give a plottable.Table"
            raise TypeError(msg)
        data = table.df
        titles = [str(cell.content) for cell in table.col_label_row.cells[1:]]
        spans = [HeaderSpan(0, label, c, c) for c, label in enumerate(titles)]
        header = HeaderLayout(data.columns, [titles], spans)
        spec = TableSpec.from_frame(data, header=header, label_cols=1)
        wrapped = cls(data, spec, PlottableBackend(table))
        return wrapped

    @property
    def loc(self) -> Indexer:
        """Select body cells by data labels, as ``DataFrame.loc``.

        Keys as ``DataFrame.loc`` takes, for the rows or as ``(rows, columns)``:
        labels, tuples or partial keys of a MultiIndex, slices, lists, boolean
        masks and functions of `data`; in the row position also ``pd.col``
        expressions (pandas 3), e.g. ``t.loc[pd.col("Q4") > 10, "Q4"]``. In the
        row position, ``pd.col`` names a data column or a row-index level; in the
        column position, a column level, e.g. ``t.loc[:, pd.col("half") == "H1"]``.
        A row label also reaches the empty rows with that key, which are not in
        `data`, e.g. ``t.loc["_chart"]``.
        """
        return self._indexer(keys.loc)

    @property
    def iloc(self) -> Indexer:
        """Select body cells by data positions, as ``DataFrame.iloc``.

        Keys as ``DataFrame.iloc`` takes: ints, slices, lists, boolean masks and
        functions of `data` that return one.
        """
        return self._indexer(keys.iloc)

    @property
    def body(self) -> grid.Selection:
        """Select every body cell, as ``t.loc[:, :]``.

        The values of `data`, without header, row labels, title rows and empty
        rows, e.g. ``t.body.heat()``.
        """
        return self._bind(keys.body(self.spec))

    @property
    def cells(self) -> Indexer:
        """Select cells by drawn positions, header and inserted rows included."""
        return self._indexer(keys.cells)

    @property
    def rows(self) -> Indexer:
        """Select whole drawn rows by data labels, row-label columns included.

        Keys as ``.loc`` takes for the rows: labels, tuples or partial keys of a
        MultiIndex, slices, lists, boolean masks, functions of `data` and
        ``pd.col`` expressions (pandas 3). A label also reaches the empty rows with
        that key, e.g. ``t.rows["_chart"]``; a label of several rows selects all.
        """
        return self._indexer(keys.rows)

    @property
    def titles(self) -> grid.Selection:
        """Select every cell of the title rows, the title texts included.

        Title rows are the rows a row style inserts above each group of rows
        (`RowStyle`). Set their look with `Selection.set`, e.g.
        ``t.titles.set(height=1.4, ha="left", va="top")``. Empty if the table has
        no title rows. Square brackets select title rows by their labels, as
        ``Series.loc`` on the title texts: ``t.titles["Fruit"]``, a list, a mask,
        or a function of the labels, e.g. ``t.titles[lambda s: s.str.startswith("F")]``.
        """
        selection = grid._Titles._of(keys.titles(self.spec), self)
        return selection

    @property
    def artists(self) -> list[Artist]:
        """Artists that styles and layers added, in drawing order.

        Rules, span and title texts of the header and row styles, and the artists
        of every layer and cell axes on the table. Sorted by ``zorder``, in the
        order added within one ``zorder``: matplotlib's drawing order within the
        table's axes. Removed artists are left out. A new list on each access.
        """
        found = [*self._style_artists, *self.layers.artists]
        live = [a for a in dict.fromkeys(found) if a.get_figure(root=False) is not None]
        ordered = sorted(live, key=lambda a: a.get_zorder())
        return ordered

    @property
    def layers(self) -> LayerGroup:
        """Layers on the table, in the order added.

        A `LayerGroup`: ``t.layers[-1]`` is the last layer, ``t.layers["shade"]``
        the layers of `shade`. A layer joins it when it is made, leaves it when
        removed, and moves into a group that takes it. The table calls
        ``update_positions`` on each layer after each layout.
        """
        if self._layers is None:
            from .layers import LayerGroup

            self._layers = LayerGroup._root(self)
        return self._layers

    @property
    def header(self) -> Indexer:
        """Select header cells by level and data column labels.

        Keys as ``(levels, columns)``. Levels are ints or, if the header has one
        row per column level, level names, e.g. ``t.header["year", :]``. The
        columns as the column position of ``.loc`` takes them, a function of
        `data` included; a ``pd.col`` expression names a column level, e.g.
        ``t.header[:, pd.col("year") == "2026"]``.
        """
        return self._indexer(keys.header)

    @property
    def labels(self) -> Indexer:
        """Select the row-label cells of rows given by data labels.

        Keys as ``.loc`` takes for the rows, or ``(rows, level)`` for the label
        cells of one row level, by int or name, e.g. ``t.labels[:, "shop"]``. A
        row label also reaches the empty rows with that key, e.g.
        ``t.labels["_chart"]``.
        """
        return self._indexer(keys.labels)

    def _indexer(self, select: Callable[..., Any]) -> Indexer:
        # selections bound to this table; functions and pd.col keys see its data
        indexer = Indexer(self.spec, select, data=self.data, wrap=self._bind)
        return indexer

    def _bind(self, cells: Any) -> grid.Selection:
        return grid.Selection._of(cells, self)

    def _use(self, selection: grid.Selection, styled_by: str | None = None) -> None:
        """Check that a selection is of the grid as drawn now; note a styling.

        `styled_by` names what styles the table with the selection
        (``Selection.set``, a layer); None for a use that styles nothing.
        """
        if selection.spec is not self.spec:
            msg = f"selection taken before {self._last_insert}; select again"
            raise ValueError(msg)
        if styled_by is not None and self._styled is None:
            self._styled = styled_by

    @contextlib.contextmanager
    def _unstyled(self) -> Iterator[None]:
        """Run the table's own `Selection.set` calls: they do not style it."""
        before = self._styled
        try:
            yield
        finally:
            self._styled = before

    # row structure (`_structure`); the verbs call these, not the module
    def _indent(self, selection: grid.Selection, steps: int) -> None:
        from . import _structure

        _structure.indent(self, selection, steps)

    def _insert_row(
        self, selection: grid.Selection, verb: str, where: str, **row: Any
    ) -> grid.Selection:
        from . import _structure

        return _structure.insert_row(self, selection, verb, where, **row)

    def _anchor(self, positions: Sequence[tuple[int, int]]) -> Bbox:
        # one live bbox per set of cells, shared while any transform holds it
        key = tuple(sorted(positions))
        bbox = self._anchors.get(key)
        if bbox is None:
            bbox = Bbox.unit()
            self._anchors[key] = bbox
            self._place(key, bbox)
        return bbox

    def _transform(self, positions: Sequence[tuple[int, int]]) -> Transform:
        bbox = self._anchor(positions)
        display = TransformedBbox(bbox, self.backend.get_transform())
        return BboxTransformTo(display)

    def _layout(self, renderer) -> None:
        self.backend.layout(renderer)

    def _update_layout(self) -> None:
        # anchors first: the layers read the cells through them
        self._update_anchors()
        if self._layers is not None:
            self._layers.update_positions()

    def _update_anchors(self) -> None:
        for key, bbox in list(self._anchors.items()):
            self._place(key, bbox)

    def _place(self, key: tuple, bbox: Bbox) -> None:
        union = Bbox.union([self.backend.bounds(row, col) for row, col in key])
        if (union.get_points() != bbox.get_points()).any():
            bbox.set_points(union.get_points())

    @property
    def frame(self) -> Frame:
        """What surrounds the grid: title, notes, footnote list, source.

        See `mpltablekit.Frame`, e.g. ``t.frame.set_title("Sales, 2025")``.
        """
        if self._frame is None:
            from .frame import Frame

            self._frame = Frame(self)
        return self._frame

    # content layers (`_content`); the layers call these, not the module
    def _set_content(self, layer: Any, on: bool) -> None:
        _content.set_content(self, layer, on)

    def _content_width(self, row: int, col: int, width: float) -> float:
        return _content.padded_width(self, row, col, width)

    def _content_row_height(self, rows: Sequence[int], renderer) -> float:
        return _content.row_height(self, rows, renderer)

    def _content_text_height(self, text: Any, renderer) -> float:
        return _content.text_height(text, renderer)

    def _cover(self, selection: grid.Selection, patch: Any) -> None:
        """Note that a patch lies over the cells, so their texts are not drawn."""
        covered = set(selection.positions)
        labels: dict[int, Any] = {}
        for position in selection.positions:
            # our cells (_BackFill) read it; the Cell stub does not know it
            cell = cast(Any, self.backend.cell(*position))
            cell._mtk_covers = (*cell._mtk_covers, patch)
            for label in self._span_texts.get(position, []):
                labels[id(label)] = label
        for label in labels.values():
            # a label that also stands over other cells still shows there
            if covered.issuperset(label.positions):
                label.text.covers = (*label.text.covers, patch)

    def _align_decimals(self, selection: grid.Selection, decimal: str) -> None:
        """Line up the decimal marks of each column; see `align_decimals`."""
        from . import _decimals

        _decimals.align(selection, decimal)

    def _shown_text(self, row: int, col: int) -> Any:
        """Return the text artist seen in a cell: a label over it, or its own."""
        covering = self._span_texts.get((row, col), [])
        return covering[0].text if covering else self.backend.cell(row, col).get_text()

    def _shown_content(self, row: int, col: int) -> Content:
        """Return the text shown in a cell, with its parts if they have looks."""
        from . import _celltext

        return _celltext.get_content(self._shown_text(row, col))

    def _last_line(self, row: int, col: int, renderer) -> Bbox:
        """Return the drawn extent of the last line of the text seen in a cell."""
        from . import _celltext

        cell = self.backend.cell(row, col)
        # plottable's cells hold .text
        text = self._shown_text(row, col) if hasattr(cell, "get_text") else cell.text
        return _celltext.last_line(cell, text, renderer)

    def _content_text(self, row: int, col: int) -> Any:
        return _content.cell_text(self, row, col)

    def _content_pads(self, row: int, col: int, renderer) -> tuple[float, float, float]:
        return _content.text_pads(self, row, col, renderer)

    def _pad_em(self, row: int, col: int, side: str) -> float | None:
        """Return the padding set for the left or the right of a cell, in em."""
        return cast(Any, self.backend.cell(row, col))._mtk_side_em(side)

    def add_note(
        self,
        text: Content,
        *,
        side: str = "below",
        loc: str = "left",
        pad: float = 4,
        **props: Any,
    ) -> TextLayer:
        """Write a note below or above the table; see `mpltablekit.add_note`."""
        from . import layers

        return layers.add_note(self, text, side=side, loc=loc, pad=pad, **props)

    def plot_column(
        self,
        col: Hashable,
        fn: Callable[..., Any],
        *,
        sharex: bool = True,
        sharey: bool = True,
        pad: Pad = 0,
        keep_text: bool = False,
        **kwargs: Any,
    ) -> list[Axes]:
        """Draw a chart in each cell of a column; see `mpltablekit.plot_column`."""
        from . import cellaxes

        return cellaxes.plot_column(
            self,
            col,
            fn,
            sharex=sharex,
            sharey=sharey,
            pad=pad,
            keep_text=keep_text,
            **kwargs,
        )

    def plot(
        self,
        col: Hashable,
        fn: Callable[..., Any],
        *,
        sharex: bool = True,
        sharey: bool = True,
        pad: Pad = 0,
        keep_text: bool = False,
        **kwargs: Any,
    ) -> list[Axes]:
        """Draw a chart in each cell of a column; short for `Table.plot_column`."""
        return self.plot_column(
            col,
            fn,
            sharex=sharex,
            sharey=sharey,
            pad=pad,
            keep_text=keep_text,
            **kwargs,
        )

    def align_below(
        self, ax: Axes, col_edges: Sequence[Any] | None = None, *, pad: float = 4
    ) -> None:
        """Place the table below an axes; see `mpltablekit.align_below`."""
        from . import align

        align.align_below(self, ax, col_edges, pad=pad)

    def align_beside(
        self,
        ax: Axes,
        row_centers: Sequence[Any] | None = None,
        *,
        side: str = "left",
        pad: float = 4,
    ) -> None:
        """Place the table beside an axes; see `mpltablekit.align_beside`."""
        from . import align

        align.align_beside(self, ax, row_centers, side=side, pad=pad)

    def align_columns(
        self,
        to: Axes | Table | Transform,
        edges: Sequence[Any] | None = None,
        *,
        side: str | None = None,
        pad: float = 4,
    ) -> None:
        """Place each data column between edges; see `mpltablekit.align_columns`."""
        from . import align

        align.align_columns(self, to, edges, side=side, pad=pad)

    def align_rows(
        self,
        to: Axes | Table | Transform,
        centers: Sequence[Any] | None = None,
        *,
        side: str | None = None,
        pad: float = 4,
    ) -> None:
        """Centre each data row on a value; see `mpltablekit.align_rows`."""
        from . import align

        align.align_rows(self, to, centers, side=side, pad=pad)


def table(
    data: pd.DataFrame,
    ax: Axes | None = None,
    *,
    header: HeaderStyle | None = None,
    header_layout: HeaderLayout | None = None,
    breaks: BreakRule | Sequence[BreakRule] | None = None,
    rows: RowStyle | None = None,
    empty_cols: Sequence[int] = (),
    formats: Mapping[Hashable, str | Callable[[Any], str]] | None = None,
    na_rep: str | None = None,
    label_width: float | None = None,
    min_col_width: float | None = None,
    spare_width: SpareWidth | Sequence[SpareWidth] = "columns",
    backend: str = "matplotlib",
    theme: str | Theme | None = None,
    **kwargs,
) -> Table:
    """Draw a DataFrame as a table.

    The column labels give the header rows (one per level) and the row labels give
    the label column. Without styles, both are plain cell texts.

    Parameters
    ----------
    data : pandas.DataFrame
        Data to draw.
    ax : matplotlib.axes.Axes, optional
        Axes to draw in. If None, the current axes.
    header : HeaderStyle, optional
        How the header is drawn, e.g. `booktabs`. With a style, cells have no
        edges unless ``edges`` is given. If None, plain header cells; a header of
        several levels is drawn as `boxed`, with the cell edges of the back end,
        so that an upper label spans its columns.
    header_layout : HeaderLayout, optional
        Header levels and spans. If None, from the columns; with a header style,
        expanded by `expand_auto` and broken by `breaks`.
    breaks : callable or sequence of callables, optional
        Break rules of the header spans, as in `HeaderLayout.from_columns`; an empty
        sequence for none. If None, `breaks_frequency` and `breaks_empty_labels`
        with a header style, so that "2025" above quarters stops at a column of the
        year itself; no rules without a header style. Not with `header_layout`.
    rows : RowStyle, optional
        How the row labels are drawn, e.g. `indented_rows`. If None, plain label
        cells.
    empty_cols : sequence of int
        Data column positions with an empty column to their left; ``len(columns)``
        adds one after the last column. A position given twice adds two columns.
        Empty columns do not shift ``loc`` and ``iloc``; they shift ``cells``.
    formats : mapping, optional
        Display text of the body cells by data column label: a format string, as
        ``"{:.1f}"``, or a callable that returns the text of a value. An empty
        string draws no text, e.g. under the charts of `Table.plot`. A missing
        value gets `na_rep`, or the ``na_rep`` of a formatter such as
        `fmt_number` if it has one.
    na_rep : str, optional
        Text of a missing value (NaN, None, NA) in a body cell, as in
        ``Styler.format``. If None, the theme's text, else an empty string.
    label_width : float, optional
        Width of each row-label column, in em of the table's font size, as
        ``t.cells[:, 0].set(width=...)`` sets it. If None, the label columns fit
        their texts at each draw.
    min_col_width : float, optional
        Least width of each data column, in em, as far as the box has room. A
        column with a set width keeps it. Only for `spare_width` "labels" and
        "wrapped": "columns" gives short columns all it can. If None, no least width.
    spare_width : {"columns", "labels", "wrapped"} or sequence of these
        Which columns get the width of the box that is left over. "columns": the
        data columns, so that they are equally wide where their texts allow it.
        "labels": the last row-label column; each data column is as wide as its
        texts. "wrapped": the columns with a wrapped text (``set(wrap=True)``), in
        equal parts. With "labels" and "wrapped", a wrapped text first gets the
        width it needs to stay on one line, as far as there is room, and an empty
        column is as wide as the average data column. In a sequence, the first
        one that the table has counts: ``["wrapped", "labels"]`` takes the wrapped
        texts if there are any, else the row labels. If it has none, as "columns".
    backend : {"matplotlib", "blume"}
        Table class that draws: matplotlib's or blume's (a fork of it with its own
        auto font size and text padding; needs the blume package).
    theme : str or Theme, optional
        Set of defaults: a `Theme` or the name of a registered one
        (`register_theme`). "report" is `report_theme`: `booktabs` rules;
        numbers formatted with `fmt_number`, by column; an en dash for missing
        values (give ``na_rep="[x]"`` for another symbol); numbers right-aligned
        and other values left-aligned; the index names in the corner cells.
        "minimal" and "striped" do the same with another look: a grey header and
        thin lines between the rows (`minimal_theme`), or a bold header and every
        other row shaded (`striped_theme`). An
        argument given here wins over the theme for what it sets: `header` (and
        its alignment), `rows` (and the label alignment), each column of
        `formats`, `na_rep`, `label_width`, ``fontsize`` and ``cellLoc`` (the
        body alignment). If None, no theme.
    **kwargs
        Forwarded to the back end: ``loc``, ``bbox``, ``edges``, ``cellLoc``,
        ``fontsize`` (which turns the auto font size off) and any keyword of
        `matplotlib.table.Table`.

    Returns
    -------
    Table
        The drawn table.

    Raises
    ------
    TypeError
        If `data` is not a DataFrame.
    ValueError
        If both `breaks` and `header_layout` are given, `theme` or `spare_width`
        is unknown, or `min_col_width` is negative.

    Notes
    -----
    Sizes are laid out at each draw, in em of the table's font size (``fontsize``,
    else 10 pt). A row is 1.2 em high, or the multiple of that set with
    ``set(height=...)``; a row with a text of several lines grows to fit it. The
    row-label columns fit their texts, a column with ``set(width=...)`` keeps its
    width, and the other columns share the rest of the axes width; `spare_width`
    gives it to the labels or to the wrapped texts instead. This matters most in a
    figure or axes of a fixed size, which is often wider than the texts need. Without
    ``bbox``, the table keeps these sizes when the figure or the axes changes
    size, placed by ``loc``; with ``bbox``, the rows stretch to fill the box.
    """
    from . import _themes

    if not isinstance(data, pd.DataFrame):
        msg = f"data must be a DataFrame, not a {type(data).__name__}"
        if hasattr(data, "to_frame"):
            msg += "; use data.to_frame()"
        elif isinstance(getattr(data, "data", None), pd.DataFrame):
            msg += "; draw its .data, and set formats and colours on the table"
        raise TypeError(msg)
    applied = _themes.get(theme) if theme is not None else _themes.Theme()
    user_header, user_rows = header is not None, rows is not None
    user_align = "cellLoc" in kwargs
    if header is None:
        header = applied.header
    if rows is None:
        rows = applied.rows
    if applied.fontsize is not None:
        kwargs.setdefault("fontsize", applied.fontsize)
    if na_rep is None:
        na_rep = applied.na_rep if applied.na_rep is not None else ""
    if breaks is not None and header_layout is not None:
        msg = "give breaks or header_layout, not both: the layout holds its breaks"
        raise ValueError(msg)
    if breaks is None and header is not None:
        breaks = DEFAULT_BREAKS
    if ax is None:
        ax = plt.gca()
    if header is not None:
        kwargs.setdefault("edges", "open")
    elif _n_levels(data, header_layout) > 1:
        # boxed spans keep the look of plain cells and draw each upper label once
        header = boxed
    if backend not in _BACKENDS:
        raise ValueError(f"backend {backend!r}: use 'matplotlib' or 'blume'")
    kinds = (spare_width,) if isinstance(spare_width, str) else tuple(spare_width)
    if not kinds or any(kind not in _sizes.SPARE_WIDTHS for kind in kinds):
        options = ", ".join(map(repr, _sizes.SPARE_WIDTHS))
        msg = f"spare_width {spare_width!r}: use {options} or a sequence of these"
        raise ValueError(msg)
    if min_col_width is not None and min_col_width < 0:
        raise ValueError(f"min_col_width {min_col_width!r}: a width in em, from 0")
    build = _Build(
        data=data,
        ax=ax,
        header=header,
        header_layout=header_layout,
        breaks=breaks,
        rows=rows,
        empty_cols=tuple(empty_cols),
        formats=dict(formats or {}),
        na_rep=na_rep,
        label_width=label_width,
        min_col_width=min_col_width or 0.0,
        spare_width=kinds,
        backend=backend,
        theme=applied,
        align={
            "body": not user_align,
            "header": not user_header,
            "labels": not user_rows,
        },
        kwargs=dict(kwargs),
    )
    drawn = _draw(build)
    return drawn


_BACKENDS: dict[str, type[MatplotlibBackend]] = {
    "matplotlib": MatplotlibBackend,
    "blume": BlumeBackend,
}


@dataclasses.dataclass(frozen=True)
class _Build:
    """Arguments of `table`, resolved: what a grid is drawn from, also again."""

    data: pd.DataFrame
    ax: Axes
    header: HeaderStyle | None
    header_layout: HeaderLayout | None
    breaks: BreakRule | Sequence[BreakRule] | None
    rows: RowStyle | None
    empty_cols: tuple[int, ...]
    formats: dict[Hashable, str | Callable[[Any], str]]
    na_rep: str
    label_width: float | None
    min_col_width: float
    spare_width: tuple[str, ...]
    backend: str
    theme: Theme
    # which alignments the theme sets: body, header, labels
    align: dict[str, bool]
    kwargs: dict[str, Any]


def _draw(
    build: _Build,
    into: Table | None = None,
    *,
    row_layout: RowLayout | None = None,
    inserted_titles: Sequence[bool] = (),
    draw_levels: bool = False,
) -> Table:
    """Draw a grid from the arguments of `table`.

    With `into`, draw it again in that table, from a changed row layout: the
    old grid and the artists of its styles are removed first.
    """
    # _styles imports this module, so it is imported here
    from . import _styles, _themes

    applied, na_rep = build.theme, build.na_rep
    parts = _styles.prepare(
        build.data,
        build.header,
        build.header_layout,
        build.rows,
        empty_cols=build.empty_cols,
        breaks=build.breaks,
        row_layout=row_layout,
        inserted_titles=inserted_titles,
        draw_levels=draw_levels,
    )
    if na_rep:
        _fill_missing(parts.spec, parts.body, parts.texts, na_rep)
    if applied.format_numbers:
        defaults = _themes.formats(parts.body)
        _format(parts.spec, parts.body, parts.texts, defaults, na_rep)
    if applied.index_names:
        _themes.write_index_names(parts)
    _format(parts.spec, parts.body, parts.texts, build.formats, na_rep)
    if into is not None:
        _themes.remove_style(into)
        _remove_grid(into)
    drawer = _BACKENDS[build.backend]()
    drawer.build(parts.spec, parts.texts, build.ax, **build.kwargs)
    drawer.sizes.min_col_width = build.min_col_width
    drawer.sizes.spare_width = build.spare_width
    if into is None:
        drawn = Table(parts.body, parts.spec, drawer)
    else:
        drawn = into
        drawn._set_grid(parts.body, parts.spec, drawer)
    drawn._build, drawn._parts = build, parts
    drawn._style_artists += _styles.draw(drawn, parts)
    if applied.align_by_type:
        _themes.align(drawn, parts, **build.align)
    _themes.draw_style(drawn, applied)
    if build.label_width is not None and parts.spec.n_label_cols:
        drawn.cells[:, 0 : parts.spec.n_label_cols].set(width=build.label_width)
    # the calls above are the table's own: only later ones style it
    drawn._styled = None
    return drawn


def _remove_grid(t: Table) -> None:
    """Remove the drawn grid of a table and the artists of its styles."""
    for artist in t._style_artists:
        if artist.get_figure(root=False) is not None:
            artist.remove()
    remove = getattr(t.backend, "remove", None)
    if remove is not None:
        remove()


def _n_levels(data: pd.DataFrame, header_layout: HeaderLayout | None) -> int:
    if header_layout is not None:
        return len(header_layout.texts)
    return data.columns.nlevels


def _format(
    spec: TableSpec,
    body: pd.DataFrame,
    texts: list[list[str]],
    formats: Mapping[Hashable, str | Callable[[Any], str]],
    na_rep: str = "",
) -> None:
    """Set the texts of the formatted body cells."""
    for label, fmt in formats.items():
        fn = fmt.format if isinstance(fmt, str) else fmt
        missing = na_rep
        if isinstance(fn, _Formatter) and fn.na_rep is not None:
            missing = fn.na_rep
        for c in keys._label_positions(spec.columns, label, "column"):
            for r in range(len(body)):
                value = body.iat[r, c]
                text = missing if _is_missing(value) else str(fn(value))
                texts[spec.drawn_row(r)][spec.drawn_col(c)] = text


def _fill_missing(
    spec: TableSpec, body: pd.DataFrame, texts: list[list[str]], na_rep: str
) -> None:
    """Set the texts of the body cells without a value to `na_rep`."""
    for r in range(len(body)):
        for c in range(body.shape[1]):
            if _is_missing(body.iat[r, c]):
                texts[spec.drawn_row(r)][spec.drawn_col(c)] = na_rep


def _texts(
    spec: TableSpec,
    body: pd.DataFrame,
    header: HeaderLayout,
    rows: RowLayout,
    inserted: Sequence[bool] = (),
) -> list[list[str]]:
    """Return the text of each drawn cell of a table without styles.

    `inserted` says for each title row, from the top, whether a verb inserted
    it: its text is drawn over the row, not in a cell.
    """
    titles = iter(text for _, text in sorted(rows.title_rows, key=lambda t: t[0]))
    skip = iter(inserted or [False] * len(rows.title_rows))
    texts = []
    for row_track in spec.drawn_rows:
        line = []
        title = ""
        if row_track.region is Region.TITLE:
            title = next(titles)
            if next(skip):
                title = ""
        for col_track in spec.drawn_cols:
            line.append(_text(row_track, col_track, body, header, rows, title))
        texts.append(line)
    return texts


def _text(row_track, col_track, body, header, rows, title: str) -> str:
    row, col = row_track.region, col_track.region
    if col is Region.EMPTY:
        return ""
    if row is Region.HEADER:
        return header.texts[row_track.pos][col_track.pos] if col is Region.BODY else ""
    if row is Region.TITLE:
        return title if col is Region.LABEL and col_track.pos == 0 else ""
    if row is Region.BODY:
        if col is Region.LABEL:
            return rows.labels[row_track.pos] if col_track.pos == 0 else ""
        value = body.iat[row_track.pos, col_track.pos]
        return "" if _is_missing(value) else str(value)
    return ""


def _is_missing(value: Any) -> bool:
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False
