"""Selections: drawn cells of a table, with a transform and the verbs.

The cells come from the selection engine (`mpltablelayers._select`), which
resolves pandas keys to positions; a `Selection` binds them to a drawn table.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, fields
from functools import cached_property
from typing import TYPE_CHECKING, Any, Literal

from ._select import gridlike as g
from ._select import keys
from ._select.cells import Cell, Cells
from ._select.spec import Region

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure
    from matplotlib.transforms import Bbox, Transform

    from ._table import Table
    from .layers import LayerGroup

__all__ = ["Selection"]


@dataclass(frozen=True, eq=False)
class Selection(Cells):
    """Drawn cells of a table, with the data keys behind them.

    Attributes
    ----------
    spec : TableSpec
        Spec the positions refer to.
    positions : tuple of (int, int)
        Drawn row and column of each selected cell, in selection order, each once.
    row_key, col_key : object
        Keys the selection was made with, for error messages.
    table : Table or None
        Drawn table the selection is bound to; None for a selection on a spec only.
    """

    table: Table | None = field(default=None, repr=False)

    @classmethod
    def _of(cls, cells: Cells, table: Table | None) -> Selection:
        """Bind cells of the engine to a drawn table."""
        values = {f.name: getattr(cells, f.name) for f in fields(Cells)}
        selection = cls(**values, table=table)
        return selection

    @cached_property
    def transform(self) -> Transform:
        """Transform from selection coordinates to display coordinates.

        (0, 0) is the bottom left and (1, 1) the top right of the bounding box of
        the selected cells, as ``ax.transAxes`` is for an axes. It follows the
        cells when the table is laid out again or the figure is resized, so any
        artist placed with it rides on the cells. For a selection with gaps (e.g.
        from `where`), the box covers the gaps too; `shade`, `outline` and `rule`
        draw one shape per block of adjacent cells instead (``per="block"``).
        """
        return self.get_table()._transform(self._nonempty())

    def get_window_extent(self, renderer: Any = None) -> Bbox:
        """Return the bounding box of the selected cells, in display coordinates.

        Lays the table out first, with `renderer` if given.
        """
        from matplotlib.transforms import Bbox

        self.get_table()._layout(renderer)
        extent = Bbox(self.transform.transform([[0.0, 0.0], [1.0, 1.0]]))
        return extent

    def __call__(self, renderer: Any = None) -> Bbox:
        """Return `get_window_extent`, so a selection is a valid ``xycoords``."""
        return self.get_window_extent(renderer)

    @property
    def values(self) -> list[Any]:
        """Value of each selected cell, in the order of `positions`.

        A body cell gives its data value. A header cell over a data column gives
        the column label at its level, a row-label cell the row label at its
        level (with one label column, the row's own label), and a cell of a title
        row its title. A corner cell (header row, label column) and a cell of an
        empty row or column give None. To keep the data values only, select the
        body cells, e.g. with `loc`.
        """
        data = self.get_table().data
        values = []
        for row, col in self.positions:
            row_track, col_track = self.spec.drawn_rows[row], self.spec.drawn_cols[col]
            if row_track.region == Region.BODY and col_track.region == Region.BODY:
                values.append(data.iat[row_track.pos, col_track.pos])
            else:
                values.append(g.label_value(self.spec, row, col))
        return values

    @property
    def value(self) -> Any:
        """Value of the only selected cell, as `values` gives it.

        Raises
        ------
        ValueError
            If the selection does not hold exactly one cell; use `values`.
        """
        return self._only("value", self.values)

    @property
    def texts(self) -> list[str]:
        """Shown text of each selected cell, in the order of `positions`.

        The text as drawn: after `formats` and after a ``text`` set with `set`.
        A cell under a text over several cells (a spanning header label, a title
        text) gives that text.
        """
        from . import _cellprops

        table = self.get_table()
        texts = [_cellprops.shown_text(table, row, col) for row, col in self.positions]
        return texts

    @property
    def text(self) -> str:
        """Shown text of the only selected cell, as `texts` gives it.

        Raises
        ------
        ValueError
            If the selection does not hold exactly one cell; use `texts`.
        """
        return self._only("text", self.texts)

    def get_table(self) -> Table:
        """Return the drawn table of the selection.

        Raises
        ------
        ValueError
            If the selection is not bound to a drawn table (``table`` is None).
        """
        if self.table is None:
            msg = "the selection is not bound to a drawn table; select from a Table"
            raise ValueError(msg)
        self.table._use(self)
        return self.table

    def get_axes(self) -> Axes:
        """Return the axes the table is drawn in.

        Raises
        ------
        ValueError
            If the selection is not bound to a drawn table, or the table is in
            no axes.
        """
        from . import _backend

        ax = _backend.get_axes(self.get_table().artist)
        return ax

    def get_figure(self) -> Figure:
        """Return the root figure the table is drawn in.

        Raises
        ------
        ValueError
            If the selection is not bound to a drawn table, or the table is in
            no figure.
        """
        from . import _backend

        fig = _backend.get_figure(self.get_axes())
        return fig

    def _nonempty(self) -> tuple[Cell, ...]:
        if not self.positions:
            raise ValueError("the selection holds no cell")
        return self.positions

    def iter_cells(self) -> Iterator[Selection]:
        """Iterate over the selected cells, each as a selection of one cell.

        The cells come in reading order: row by row from the top, each row from
        the left, whatever the selection order. Each is a `Selection` of the same
        table, so every verb works on it, as the parts that pandas' ``items``
        and ``iterrows`` yield are frames and series.

        Yields
        ------
        Selection
            One selected cell.

        Examples
        --------
        >>> for cell in t.loc[:, "Q4"].iter_cells():
        ...     cell.set(color="C3" if cell.values[0] < 0 else "black")
        """
        yield from super().iter_cells()

    def set(
        self,
        *,
        na_action: Literal["ignore"] | None = None,
        pass_cell: bool = False,
        **props: Any,
    ) -> Selection:
        """Set properties of the selected cells, their texts, rows and columns.

        A key goes to one place. Cell keys: ``facecolor``, ``edgecolor``,
        ``linewidth`` (the edge width), ``linestyle``, ``fill``, ``hatch``,
        ``antialiased``, ``visible_edges`` ("closed", "open", "horizontal",
        "vertical" or a substring of "BRTL") and ``pad`` (horizontal text padding,
        in em of the cell's font size). Text keys: any property of
        `matplotlib.text.Text`, e.g. ``color``, ``fontweight``, ``fontsize``,
        ``ha``, ``va``, ``visible`` or ``text``. A key that a cell and a text both
        have (``color``, ``alpha``, ``visible``, ``zorder``) goes to the text.
        Row and column keys: ``height`` and ``width``. matplotlib's aliases work
        (``fc``, ``lw``, ``ha``, ``va``, ...).
        Natural mode: per cell; each selected cell gets the properties, so there
        is no ``per=``.

        A text over several cells (a spanning header label, a title text) is the
        text of each cell it covers: a text key set on any of them sets it.

        A property given as a callable is called once per cell with the cell's
        value (see `values`), as ``DataFrame.map``, and sets what it returns; a
        return value of None leaves the property of that cell unchanged. If the
        selection holds a body cell, the callable runs on the body cells only and
        the other cells keep the property; if it holds no body cell (header,
        label and title cells), it runs on their labels. For ``height`` and
        ``width`` the last selected cell of a row or column wins. A
        callable is always read as a function of the value, also for a property
        whose matplotlib value may be a callable (``picker``).

        Parameters
        ----------
        na_action : {None, "ignore"}
            If None, the cells without a value change too; a callable is called
            on them with NaN or None, as ``DataFrame.map``. If "ignore", the
            cells without a value (missing data, or an empty or corner cell) keep
            every property, given as a value or as a callable. A ``height`` or
            ``width`` then needs one cell with a value in the row or column.
        pass_cell : bool
            If True, each callable gets the cell as a `Selection` of one cell
            instead of its value: ``cell.value``, ``cell.text``, ``cell.region``,
            ``cell.keys()`` and ``cell.layers``. It runs on the same cells. All
            callables of one call get the same kind of argument.
        **props
            Properties to set; each a value or a callable of the cell's value.
            ``height`` is a multiple of the table's base row height (1.2 em) and
            sets every selected row as a whole; a row with a text of several
            lines is at least as high as that text needs.
            ``width`` is in em of the table's font size and sets every selected
            column as a whole, also a label column; it stays when the figure
            changes size. ``va="top"`` or
            ``"bottom"`` places the text a quarter of its font size from the edge.

        Returns
        -------
        Selection
            The selection itself, so calls chain.

        Raises
        ------
        AttributeError
            If a key is neither a cell nor a text property; nothing is set.
        NotImplementedError
            On a plottable table, for ``height``, ``width``, ``va``, ``pad`` and
            ``visible_edges``.

        Warns
        -----
        UserWarning
            Once per table, for ``fontsize`` while the table sizes its font
            automatically, which overwrites the size at each draw.

        Examples
        --------
        >>> t.header[0, :].set(fontweight="bold", height=1.4, va="bottom")
        >>> t.loc["Total", :].set(facecolor="0.9", linewidth=1.5, visible_edges="T")
        >>> t.labels[:].set(visible=False)
        >>> t.loc[:, :].set(color=lambda v: "C3" if v < 0 else None)
        >>> t.header[0, :].set(fontweight=lambda s: "bold" if s == "A" else None)
        >>> t.loc[:, :].set(
        ...     color=lambda cell: "C3" if cell.text.startswith("-") else None,
        ...     pass_cell=True,
        ... )
        """
        from . import _cellprops

        if self.table is not None:
            self.table._use(self, "Selection.set")
        _cellprops.apply(self, props, na_action=na_action, pass_cell=pass_cell)
        return self

    # a bound selection takes its data from the table; the public signature stays
    def where(self, cond: Any) -> Selection:  # ty: ignore[invalid-method-override]
        """Return the selected cells that meet a condition, as ``DataFrame.where``.

        The condition sees the data of the selected body cells: the rows and
        columns of `data` they cover, with the cells outside the selection set
        to NaN, as after an earlier ``where``. The result keeps the selection
        order and may have gaps; `shade`, `outline` and `rule` then draw one shape per
        block of adjacent cells.

        Parameters
        ----------
        cond : pandas.Series, pandas.DataFrame, array, callable or pd.col expression
            Condition. A ``pd.col`` expression (pandas 3) or a boolean Series is a
            row condition: it keeps every selected cell of a data row where it is
            True, row-label and empty columns included. A ``pd.col`` name is a
            column of the data seen or a row-index level, as for `loc`. A boolean
            DataFrame, or a boolean array of the shape of the data seen, is a cell
            mask: it keeps the selected body cells where it is True. A callable is
            called with the data seen and returns either. A Series or DataFrame is
            aligned by labels; a label it lacks counts as False.

        Returns
        -------
        Selection
            The cells that meet the condition, on the same table.

        Raises
        ------
        ValueError
            If the selection holds no body cell; if the condition is not boolean,
            has the wrong shape or shares no label with the data seen; or if a
            ``pd.col`` expression gives a DataFrame (a top level of MultiIndex
            columns), where pandas' ``where`` would select nothing, silently.

        Examples
        --------
        >>> t.loc[:, ["Q3", "Q4"]].where(pd.col("Q4") > 10).shade()
        >>> t.loc[:, :].where(lambda d: d == d.max()).outline()
        """
        data = self.get_table().data
        found = Cells.where(self, cond, data).positions
        selection = Selection(self.spec, found, self.row_key, self.col_key, self.table)
        return selection

    @property
    def layers(self) -> LayerGroup:
        """Layers of the table that overlap the selection, in the order added.

        A layer overlaps if its selection shares at least one cell with this
        selection; a layer over the whole table (e.g. a `heat` of all cells or a
        note) is in the layers of every selection. The result is a view, as a
        label lookup of `Table.layers`: ``sel.layers["shade"]`` selects by
        label and ``sel.layers.remove()`` removes these layers, whole.

        Raises
        ------
        ValueError
            If the selection is not bound to a drawn table.
        """
        from .layers import LayerGroup

        cells = set(self.positions)
        found = [
            layer
            for layer in self.get_table().layers
            if cells.intersection(layer.selection.positions)
        ]
        return LayerGroup._of(self, found)

    def _with(self, positions: tuple[Cell, ...]) -> Selection:
        # a plain Selection, also from a subclass such as _Titles
        return Selection(self.spec, positions, table=self.table)

    def _same(self, other: Cells) -> Cells:
        if not isinstance(other, Selection) or other.table is not self.table:
            raise ValueError("a set operation needs two selections of the same table")
        return super()._same(other)

    # Text shortcuts for one `set` property each, imported late.

    def bold(self, *args: Any, **kwargs: Any) -> Selection:
        """Set the texts bold; see `mpltablelayers.bold`."""
        from . import textstyle

        return textstyle.bold(self, *args, **kwargs)

    def italic(self, *args: Any, **kwargs: Any) -> Selection:
        """Set the texts italic; see `mpltablelayers.italic`."""
        from . import textstyle

        return textstyle.italic(self, *args, **kwargs)

    def color(self, *args: Any, **kwargs: Any) -> Selection:
        """Set the text colour; see `mpltablelayers.color`."""
        from . import textstyle

        return textstyle.color(self, *args, **kwargs)

    # Row structure: one-line delegates to `structure`, imported late.

    def indent(self, *args: Any, **kwargs: Any) -> Selection:
        """Indent the row labels; see `mpltablelayers.indent`."""
        from . import structure

        return structure.indent(self, *args, **kwargs)

    def insert_title_row(self, *args: Any, **kwargs: Any) -> Selection:
        """Insert a title row; see `mpltablelayers.insert_title_row`."""
        from . import structure

        return structure.insert_title_row(self, *args, **kwargs)

    def insert_empty_row(self, *args: Any, **kwargs: Any) -> Selection:
        """Insert an empty row; see `mpltablelayers.insert_empty_row`."""
        from . import structure

        return structure.insert_empty_row(self, *args, **kwargs)

    # Layers: one-line delegates to `layers`, imported late (matplotlib).

    def shade(self, *args: Any, **kwargs: Any) -> Selection:
        """Fill the box of the selection; see `mpltablelayers.shade`."""
        from . import layers

        return layers.shade(self, *args, **kwargs)

    def span(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw one cell over the selection; see `mpltablelayers.span`."""
        from . import layers

        return layers.span(self, *args, **kwargs)

    def outline(self, *args: Any, **kwargs: Any) -> Selection:
        """Outline the selection; see `mpltablelayers.outline`."""
        from . import layers

        return layers.outline(self, *args, **kwargs)

    def annotate(self, *args: Any, **kwargs: Any) -> Selection:
        """Annotate a point of the selection; see `mpltablelayers.annotate`."""
        from . import layers

        return layers.annotate(self, *args, **kwargs)

    def rule(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw a line along one edge; see `mpltablelayers.rule`."""
        from . import layers

        return layers.rule(self, *args, **kwargs)

    def map(
        self,
        func: Any,
        na_action: str | None = None,
        pass_cell: bool = False,
    ) -> Selection:
        """Call a function for each cell, with its value or with the cell itself.

        Natural mode: per cell, so there is no ``per=``. As ``Series.map``,
        `func` is called once per selected cell with its value: the data of a
        body cell, the label of a header or row-label cell, as in `set`. It
        returns a ``matplotlib.offsetbox`` box (``TextArea``, ``HPacker``,
        ``VPacker``, ``OffsetImage`` and so on), which is drawn in the cell as
        `CellContent`: it hides the cell text, makes room for itself and
        follows the cell font size. If it returns None, the cell
        keeps its text.

        With ``pass_cell=True``, `func` gets the cell, a `Selection` of one
        cell, and acts on it with any verb: ``cell.set(...)``,
        ``cell.outline()``, ``cell.add_content(box)``, ``cell.add_axes()``. The
        value is ``cell.value``.

        A box is made when `map` is called: style the cells first, as with
        `CellContent`. There is no function ``mtl.map``, so that a star
        import does not shadow the builtin. For a function of each column or
        row, use `apply`; to style the cells that meet a condition, `where`
        and `set`.

        Parameters
        ----------
        func : callable
            Function of a cell's value that returns a box or None. With
            `pass_cell`, a function of the cell; a box it returns is drawn too,
            and any other result is not used, so it may return what a verb
            returns.
        na_action : {None, "ignore"}
            If None, call `func` on cells without a value too (missing data,
            or None for an empty or corner cell), as ``Series.map``. If
            "ignore", skip them.
        pass_cell : bool
            If True, call `func` with the cell instead of its value, as in
            `set`.

        Returns
        -------
        Selection
            The selection itself, so calls chain.

        Raises
        ------
        TypeError
            If `func` returns something other than a box or None; with
            `pass_cell`, if it returns a dict (call ``cell.set`` instead).
        ValueError
            If `na_action` is not one of the values above.

        Examples
        --------
        >>> from matplotlib.offsetbox import HPacker, TextArea
        >>> def split(text):
        ...     main, _, rest = text.partition(" (")
        ...     if not rest:
        ...         return None
        ...     note = TextArea("(" + rest, textprops={"color": "0.5"})
        ...     return HPacker(children=[TextArea(main), note], sep=3)
        >>> t.loc[:, "Name"].map(split)

        >>> def mark(cell):
        ...     if cell.value < 0:
        ...         cell.set(color="C3").outline(edgecolor="C3")
        >>> t.loc[:, "Change"].map(mark, pass_cell=True)
        """
        from . import layers

        return layers._map(self, func, na_action, pass_cell)

    def apply(self, *args: Any, **kwargs: Any) -> Selection:
        """Call a function on each column or row; see `mpltablelayers.apply`."""
        from . import layers

        return layers.apply(self, *args, **kwargs)

    def add_content(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a box in the cell; see `mpltablelayers.add_content`."""
        from . import layers

        return layers.add_content(self, *args, **kwargs)

    def heat(self, *args: Any, **kwargs: Any) -> Selection:
        """Fill each cell by its value; see `mpltablelayers.heat`."""
        from . import layers

        return layers.heat(self, *args, **kwargs)

    def data_bars(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw a bar in each cell by its value; see `mpltablelayers.data_bars`."""
        from . import cellmarks

        return cellmarks.data_bars(self, *args, **kwargs)

    def icons(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw an icon in each cell by its value; see `mpltablelayers.icons`."""
        from . import cellmarks

        return cellmarks.icons(self, *args, **kwargs)

    def images(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw an image in each cell by its value; see `mpltablelayers.images`."""
        from . import cellmarks

        return cellmarks.images(self, *args, **kwargs)

    def delta_arrows(self, *args: Any, **kwargs: Any) -> Selection:
        """Draw an arrow in each cell by its sign; see `mpltablelayers.delta_arrows`."""
        from . import cellmarks

        return cellmarks.delta_arrows(self, *args, **kwargs)

    def ratings(self, *args: Any, **kwargs: Any) -> Selection:
        """Show each cell's value as rating symbols; see `mpltablelayers.ratings`."""
        from . import cellsymbols

        return cellsymbols.ratings(self, *args, **kwargs)

    def status(self, *args: Any, **kwargs: Any) -> Selection:
        """Mark each cell by its category; see `mpltablelayers.status`."""
        from . import cellsymbols

        return cellsymbols.status(self, *args, **kwargs)

    def highlight_max(self, *args: Any, **kwargs: Any) -> Selection:
        """Shade the largest values; see `mpltablelayers.highlight_max`."""
        from . import highlight

        return highlight.highlight_max(self, *args, **kwargs)

    def highlight_min(self, *args: Any, **kwargs: Any) -> Selection:
        """Shade the smallest values; see `mpltablelayers.highlight_min`."""
        from . import highlight

        return highlight.highlight_min(self, *args, **kwargs)

    def highlight_between(self, *args: Any, **kwargs: Any) -> Selection:
        """Shade values in a range; see `mpltablelayers.highlight_between`."""
        from . import highlight

        return highlight.highlight_between(self, *args, **kwargs)

    def highlight_null(self, *args: Any, **kwargs: Any) -> Selection:
        """Shade missing values; see `mpltablelayers.highlight_null`."""
        from . import highlight

        return highlight.highlight_null(self, *args, **kwargs)

    def add_bracket(self, *args: Any, **kwargs: Any) -> Any:
        """Bracket one side of the selection; see `mpltablelayers.add_bracket`."""
        from . import brackets

        return brackets.add_bracket(self, *args, **kwargs)

    def add_badge(self, *args: Any, **kwargs: Any) -> Any:
        """Write a badge next to the selection; see `mpltablelayers.add_badge`."""
        from . import brackets

        return brackets.add_badge(self, *args, **kwargs)

    def add_footnote(self, *args: Any, **kwargs: Any) -> Any:
        """Mark each cell and list the note; see `mpltablelayers.add_footnote`."""
        from . import footnotes

        return footnotes.add_footnote(self, *args, **kwargs)

    def add_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes over the selection; see `mpltablelayers.add_axes`."""
        from . import cellaxes

        return cellaxes.add_axes(self, *args, **kwargs)

    def add_row_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes on the column centres; see `mpltablelayers.add_row_axes`."""
        from . import links

        return links.add_row_axes(self, *args, **kwargs)

    def add_column_axes(self, *args: Any, **kwargs: Any) -> Any:
        """Add an axes on the row centres; see `mpltablelayers.add_column_axes`."""
        from . import links

        return links.add_column_axes(self, *args, **kwargs)

    def add_color_key(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a swatch beside each cell; see `mpltablelayers.add_color_key`."""
        from . import links

        return links.add_color_key(self, *args, **kwargs)

    def add_connection(self, *args: Any, **kwargs: Any) -> Any:
        """Draw a line to another axes or table; see `mpltablelayers.add_connection`."""
        from . import links

        return links.add_connection(self, *args, **kwargs)


@dataclass(frozen=True, eq=False)
class _Titles(Selection):
    """All title rows, which also select title rows by label: ``t.titles["A"]``."""

    def __getitem__(self, key: Any) -> Selection:
        selection = Selection._of(keys.titles(self.spec, key), self.table)
        return selection
