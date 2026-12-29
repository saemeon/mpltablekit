"""Selections: drawn cells of a table, with a transform and the verbs.

The cells come from the selection engine (`mpltablekit._select`), which
resolves pandas keys to positions; a `Selection` binds them to a drawn table.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, fields, replace
from functools import cached_property
from typing import TYPE_CHECKING, Any, Literal

from ._select import gridlike as g
from ._select import keys
from ._select.cells import Cell, Cells
from ._select.spec import Region

if TYPE_CHECKING:
    import pandas as pd
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap, Normalize
    from matplotlib.figure import Figure
    from matplotlib.offsetbox import OffsetBox
    from matplotlib.transforms import Bbox, Transform

    from ._table import Table
    from .cellmarks import _Image
    from .layers import (
        CellContent,
        Content,
        Inset,
        Layer,
        LayerGroup,
        LinkLayer,
        Pad,
        TextLayer,
    )
    from .textstyle import Choice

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
    _inset: Inset | None = field(default=None, repr=False)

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
        whole = self.get_table()._transform(self._nonempty())
        if self._inset is None:
            return whole
        return self._inset.transform(whole, self.get_figure())

    def inset(
        self,
        width: float | None = None,
        height: float | None = None,
        loc: str = "center",
        *,
        pad: Pad = 0,
    ) -> Selection:
        """Return a selection of a part of the box of the cells.

        What draws on the selection draws in the part, e.g. a badge in a corner
        or a stripe at an edge. A verb that draws per cell takes the part of each
        cell. The cells stay the same: `set` and the text verbs change the full
        cells, and the table makes no room for the part.

        Parameters
        ----------
        width, height : float or None
            Size of the part, in points. If None, the full width (height) less
            the pad.
        loc : str
            Place of the part, by the names of ``Axes.legend``: ``"upper left"``,
            ``"upper center"``, ``"upper right"``, ``"center left"``,
            ``"center"``, ``"center right"``, ``"lower left"``,
            ``"lower center"`` or ``"lower right"``; ``"left"`` and ``"right"``
            are the middle of that side.
        pad : float or (float, float)
            Space between the part and the edges of the cells, in points; a pair
            gives the horizontal and the vertical pad.

        Returns
        -------
        Selection
            The same cells, with the `transform` of the part.

        Examples
        --------
        >>> t.body.inset(4, loc="left").heat()
        >>> t.loc["Total", "Q4"].inset(6, 6, "upper right", pad=2).shade(color="C3")
        """
        from .layers import _INSET_LOCS, Inset

        if loc not in _INSET_LOCS:
            raise ValueError(f"loc {loc!r}: use one of {', '.join(_INSET_LOCS)}")
        if self._inset is not None:
            raise ValueError("this selection is an inset; take the part of the cells")
        return replace(self, _inset=Inset(width, height, loc, pad))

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
        "vertical" or a substring of "BRTL"), ``pad`` (text padding at the left and the
        right, in em of the cell's font size), and ``pad_left``, ``pad_right``,
        ``pad_top`` and ``pad_bottom`` for one side. Text keys: any property of
        `matplotlib.text.Text`, e.g. ``color``, ``fontweight``, ``fontsize``,
        ``ha``, ``va``, ``visible``, ``rotation``, ``wrap``, ``text`` or ``url`` (a
        link on the text in SVG and PDF files), and ``max_lines``. A key that a cell
        and a text both have (``color``, ``alpha``, ``visible``, ``zorder``) goes to
        the text.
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
            ``pad_left`` and ``pad_right`` win over ``pad``, unless ``pad`` is set
            later; ``pad_top`` and ``pad_bottom`` make the row at least one em per
            line plus the two pads high. A centred text stands in the middle of
            the room that is left. None takes the padding of a side back.
            A row grows to fit a text with a ``rotation``, in any row of the
            table. ``wrap=True`` breaks the text between words at the width of its
            cells, and the row grows; the column then asks for its longest word
            only, and a label column shares the free width as the data columns
            do. ``max_lines`` cuts the text at the width of its cells after that
            many lines, with an ellipsis: ``max_lines=1`` shortens a long text to
            one line. Both leave a rotated text as it is, and `texts` gives the
            whole text.
            ``text`` is a string, or a list of parts for words with a look of
            their own; a part is a string, or a pair of a string and text
            properties (colour and font), e.g.
            ``[("Note:", {"fontweight": "bold"}), " in per cent"]``. `texts` gives
            the letters without the looks. A text with parts cannot be rotated.

        Returns
        -------
        Selection
            The selection itself, so calls chain.

        Notes
        -----
        ``va="center"`` centres the line with the room for descenders, so digits and
        capitals stand a little high in a large font. ``va="center_baseline"``
        centres them better; texts with descenders then stand lower.

        matplotlib measures a text without its ``fontfeatures``. With
        ``fontfeatures=["tnum"]`` (digits of one width) the drawn width can differ
        from the measured one, so right-aligned numbers do not line up. Use a font
        whose digits have one width by default.

        Raises
        ------
        AttributeError
            If a key is neither a cell nor a text property; nothing is set.
        NotImplementedError
            On a plottable table, for ``height``, ``width``, ``va``, the pads,
            ``max_lines`` and ``visible_edges``.

        Warns
        -----
        UserWarning
            Once per table, for ``fontsize`` while the table sizes its font
            automatically, which overwrites the size at each draw.
        UserWarning
            For ``edgecolor``, ``linewidth`` or ``linestyle`` if the edges of all
            selected cells are hidden, as a header style does, so nothing shows.

        Examples
        --------
        >>> t.header[0, :].set(fontweight="bold", height=1.4, va="bottom")
        >>> t.loc["Total", :].set(facecolor="0.9", linewidth=1.5, visible_edges="T")
        >>> t.loc["Total", "Note"].set(text=[("Note:", {"color": "C3"}), " estimate"])
        >>> t.loc[:, :].set(pad_top=0.4, pad_bottom=0.4)
        >>> t.labels[:].set(visible=False)
        >>> t.header[:].set(rotation=90, va="bottom")
        >>> t.loc[:, "Remark"].set(wrap=True, width=20)
        >>> t.labels["Oslo"].set(url="https://example.org/oslo")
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

    def bold(
        self,
        value: Choice = True,
        *,
        na_action: Literal["ignore"] | None = None,
        pass_cell: bool = False,
    ) -> Selection:
        """Set the texts bold; see `mpltablekit.bold`."""
        from . import textstyle

        return textstyle.bold(self, value, na_action=na_action, pass_cell=pass_cell)

    def italic(
        self,
        value: Choice = True,
        *,
        na_action: Literal["ignore"] | None = None,
        pass_cell: bool = False,
    ) -> Selection:
        """Set the texts italic; see `mpltablekit.italic`."""
        from . import textstyle

        return textstyle.italic(self, value, na_action=na_action, pass_cell=pass_cell)

    def color(
        self,
        value: Any,
        *,
        na_action: Literal["ignore"] | None = None,
        pass_cell: bool = False,
    ) -> Selection:
        """Set the text colour; see `mpltablekit.color`."""
        from . import textstyle

        return textstyle.color(self, value, na_action=na_action, pass_cell=pass_cell)

    def align_decimals(self, *, decimal: str = ".") -> Selection:
        """Line up the decimal marks; see `mpltablekit.align_decimals`."""
        from . import textstyle

        return textstyle.align_decimals(self, decimal=decimal)

    # Row structure: one-line delegates to `structure`, imported late.

    def indent(self, steps: int = 1) -> Selection:
        """Indent the row labels; see `mpltablekit.indent`."""
        from . import structure

        return structure.indent(self, steps)

    def insert_title_row(self, text: str, where: str = "above") -> Selection:
        """Insert a title row; see `mpltablekit.insert_title_row`."""
        from . import structure

        return structure.insert_title_row(self, text, where)

    def insert_empty_row(
        self, where: str = "above", height: float = 1.0, key: Hashable | None = None
    ) -> Selection:
        """Insert an empty row; see `mpltablekit.insert_empty_row`."""
        from . import structure

        return structure.insert_empty_row(self, where, height, key)

    # Layers: one-line delegates to `layers`, imported late (matplotlib).

    def shade(
        self, facecolor: Any = "0.9", *, per: str = "block", pad: Pad = 0, **props: Any
    ) -> Selection:
        """Fill the box of the selection; see `mpltablekit.shade`."""
        from . import layers

        return layers.shade(self, facecolor, per=per, pad=pad, **props)

    def span(self, text: Content | None = None, **props: Any) -> Selection:
        """Draw one cell over the selection; see `mpltablekit.span`."""
        from . import layers

        return layers.span(self, text, **props)

    def outline(
        self,
        kind: str = "box",
        *,
        per: str = "block",
        pad: Pad = 0,
        rounding: float = 4,
        inside: bool = False,
        **props: Any,
    ) -> Selection:
        """Outline the selection; see `mpltablekit.outline`."""
        from . import layers

        return layers.outline(
            self, kind, per=per, pad=pad, rounding=rounding, inside=inside, **props
        )

    def annotate(
        self,
        text: str,
        xy: tuple[float, float] = (0.5, 0.5),
        xytext: tuple[float, float] | None = None,
        textcoords: Any = None,
        arrowprops: dict | None = None,
        *,
        per: str = "block",
        **kwargs: Any,
    ) -> Selection:
        """Annotate a point of the selection; see `mpltablekit.annotate`."""
        from . import layers

        return layers.annotate(
            self, text, xy, xytext, textcoords, arrowprops, per=per, **kwargs
        )

    def rule(
        self, where: str = "below", *, per: str = "block", trim: float = 0, **props: Any
    ) -> Selection:
        """Draw a line along one edge; see `mpltablekit.rule`."""
        from . import layers

        return layers.rule(self, where, per=per, trim=trim, **props)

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
        `CellContent`. There is no function ``mtk.map``, so that a star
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

    def apply(
        self, func: Callable[..., Any], axis: int | str | None = 0, **kwargs: Any
    ) -> Selection:
        """Call a function on each column or row; see `mpltablekit.apply`."""
        from . import layers

        return layers.apply(self, func, axis, **kwargs)

    def add_content(
        self,
        box: OffsetBox,
        *,
        xy: tuple[float, float] | None = None,
        box_alignment: tuple[float, float] | None = None,
        fontsize: float | None = None,
        in_layout: bool = True,
        **props: Any,
    ) -> CellContent:
        """Draw a box in the cell; see `mpltablekit.add_content`."""
        from . import layers

        return layers.add_content(
            self,
            box,
            xy=xy,
            box_alignment=box_alignment,
            fontsize=fontsize,
            in_layout=in_layout,
            **props,
        )

    def heat(
        self,
        cmap: str | Colormap | None = None,
        norm: Normalize | None = None,
        *,
        by: str = "all",
        colorbar: bool | dict[str, Any] = False,
        **props: Any,
    ) -> Selection:
        """Fill each cell by its value; see `mpltablekit.heat`."""
        from . import layers

        return layers.heat(self, cmap, norm, by=by, colorbar=colorbar, **props)

    def data_bars(
        self,
        *,
        vmin: float | None = None,
        vmax: float | None = None,
        color: Any = "0.75",
        negative_color: Any = "#e4a9a7",
        height: float = 0.6,
        pad: float = 2,
        zero_line: bool = True,
        cmap: str | Colormap | None = None,
        norm: Normalize | None = None,
        in_layout: bool = False,
        loc: str = "left",
        width: float = 40,
        **props: Any,
    ) -> Selection:
        """Draw a bar in each cell by its value; see `mpltablekit.data_bars`."""
        from . import cellmarks

        return cellmarks.data_bars(
            self,
            vmin=vmin,
            vmax=vmax,
            color=color,
            negative_color=negative_color,
            height=height,
            pad=pad,
            zero_line=zero_line,
            cmap=cmap,
            norm=norm,
            in_layout=in_layout,
            loc=loc,
            width=width,
            **props,
        )

    def icons(
        self,
        thresholds: Sequence[float],
        glyphs: Sequence[str],
        *,
        colors: Sequence[Any] | None = None,
        loc: str = "left",
        offset: float = 3,
        in_layout: bool = False,
        align: str = "text",
        cmap: str | Colormap | None = None,
        norm: Normalize | None = None,
        **props: Any,
    ) -> Selection:
        """Draw an icon in each cell by its value; see `mpltablekit.icons`."""
        from . import cellmarks

        return cellmarks.icons(
            self,
            thresholds,
            glyphs,
            colors=colors,
            loc=loc,
            offset=offset,
            in_layout=in_layout,
            align=align,
            cmap=cmap,
            norm=norm,
            **props,
        )

    def two_line(
        self,
        second: str | Sequence[Any] | Mapping[Hashable, Any] | Callable[[Any], Any],
        *,
        sep: float = 2,
        **props: Any,
    ) -> Selection:
        """Write a second line under each text; see `mpltablekit.two_line`."""
        from . import cellmarks

        return cellmarks.two_line(self, second, sep=sep, **props)

    def images(
        self,
        mapping: Mapping[Any, _Image] | pd.Series | Callable[[Any], _Image | None],
        *,
        pad: Pad = 0,
        aspect: Literal["equal", "auto"] = "equal",
        in_layout: bool = False,
        **props: Any,
    ) -> Selection:
        """Draw an image in each cell by its value; see `mpltablekit.images`."""
        from . import cellmarks

        return cellmarks.images(
            self, mapping, pad=pad, aspect=aspect, in_layout=in_layout, **props
        )

    def delta_arrows(
        self,
        *,
        up: str = "▲",
        down: str = "▼",
        colors: tuple[Any, Any] = ("#4a7ab5", "#c0504d"),
        loc: str = "left",
        offset: float = 3,
        in_layout: bool = False,
        align: str = "text",
        **props: Any,
    ) -> Selection:
        """Draw an arrow in each cell by its sign; see `mpltablekit.delta_arrows`."""
        from . import cellmarks

        return cellmarks.delta_arrows(
            self,
            up=up,
            down=down,
            colors=colors,
            loc=loc,
            offset=offset,
            in_layout=in_layout,
            align=align,
            **props,
        )

    def ratings(
        self,
        *,
        scale: int = 5,
        symbols: Sequence[str] = "☆★",
        vmin: float = 0,
        vmax: float | None = None,
        sep: str = "",
        **props: Any,
    ) -> Selection:
        """Show each cell's value as rating symbols; see `mpltablekit.ratings`."""
        from . import cellsymbols

        return cellsymbols.ratings(
            self, scale=scale, symbols=symbols, vmin=vmin, vmax=vmax, sep=sep, **props
        )

    def status(
        self,
        mapping: Mapping[Any, str | tuple[str, Any]],
        *,
        word: bool = True,
        sep: str = "  ",
        **props: Any,
    ) -> Selection:
        """Mark each cell by its category; see `mpltablekit.status`."""
        from . import cellsymbols

        return cellsymbols.status(self, mapping, word=word, sep=sep, **props)

    def highlight_max(
        self,
        *,
        axis: int | str | None = 0,
        facecolor: Any = "#e3eef8",
        pad: Pad = 0,
        **props: Any,
    ) -> Selection:
        """Shade the largest values; see `mpltablekit.highlight_max`."""
        from . import highlight

        return highlight.highlight_max(
            self, axis=axis, facecolor=facecolor, pad=pad, **props
        )

    def highlight_min(
        self,
        *,
        axis: int | str | None = 0,
        facecolor: Any = "#e3eef8",
        pad: Pad = 0,
        **props: Any,
    ) -> Selection:
        """Shade the smallest values; see `mpltablekit.highlight_min`."""
        from . import highlight

        return highlight.highlight_min(
            self, axis=axis, facecolor=facecolor, pad=pad, **props
        )

    def highlight_between(
        self,
        left: float | Sequence[float] | None = None,
        right: float | Sequence[float] | None = None,
        *,
        axis: int | str | None = 0,
        inclusive: str = "both",
        facecolor: Any = "#e3eef8",
        pad: Pad = 0,
        **props: Any,
    ) -> Selection:
        """Shade values in a range; see `mpltablekit.highlight_between`."""
        from . import highlight

        return highlight.highlight_between(
            self,
            left,
            right,
            axis=axis,
            inclusive=inclusive,
            facecolor=facecolor,
            pad=pad,
            **props,
        )

    def highlight_null(
        self, *, facecolor: Any = "#e3eef8", pad: Pad = 0, **props: Any
    ) -> Selection:
        """Shade missing values; see `mpltablekit.highlight_null`."""
        from . import highlight

        return highlight.highlight_null(self, facecolor=facecolor, pad=pad, **props)

    def add_bracket(
        self,
        side: str = "right",
        text: str | None = None,
        *,
        kind: str = "square",
        outside: bool = False,
        pad: float = 3,
        depth: float = 5,
        labelpad: float = 3,
        textprops: dict[str, Any] | None = None,
        **props: Any,
    ) -> LayerGroup:
        """Bracket one side of the selection; see `mpltablekit.add_bracket`."""
        from . import brackets

        return brackets.add_bracket(
            self,
            side,
            text,
            kind=kind,
            outside=outside,
            pad=pad,
            depth=depth,
            labelpad=labelpad,
            textprops=textprops,
            **props,
        )

    def add_badge(
        self,
        text: str,
        *,
        side: str = "right",
        offset: float = 2,
        per: str = "block",
        **props: Any,
    ) -> TextLayer | LayerGroup:
        """Write a badge next to the selection; see `mpltablekit.add_badge`."""
        from . import brackets

        return brackets.add_badge(
            self, text, side=side, offset=offset, per=per, **props
        )

    def add_footnote(
        self, text: str, *, marks: str | Sequence[str] | None = None, **props: Any
    ) -> Layer:
        """Mark each cell and list the note; see `mpltablekit.add_footnote`."""
        from . import footnotes

        return footnotes.add_footnote(self, text, marks=marks, **props)

    def add_axes(self, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any) -> Axes:
        """Add an axes over the selection; see `mpltablekit.add_axes`."""
        from . import cellaxes

        return cellaxes.add_axes(self, pad, axis_off=axis_off, **kwargs)

    def add_row_axes(
        self, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any
    ) -> Axes:
        """Add an axes on the column centres; see `mpltablekit.add_row_axes`."""
        from . import links

        return links.add_row_axes(self, pad, axis_off=axis_off, **kwargs)

    def add_column_axes(
        self, pad: Pad = 0, *, axis_off: bool = True, **kwargs: Any
    ) -> Axes:
        """Add an axes on the row centres; see `mpltablekit.add_column_axes`."""
        from . import links

        return links.add_column_axes(self, pad, axis_off=axis_off, **kwargs)

    def add_color_key(
        self,
        colors: Sequence[Any],
        *,
        kind: str | None = None,
        side: str = "left",
        size: float = 8,
        pad: float = 3,
        **props: Any,
    ) -> LayerGroup:
        """Draw a swatch beside each cell; see `mpltablekit.add_color_key`."""
        from . import links

        return links.add_color_key(
            self, colors, kind=kind, side=side, size=size, pad=pad, **props
        )

    def add_connection(
        self,
        to: tuple[float, float] | Selection,
        axes: Axes | None = None,
        xy: tuple[float, float] = (1, 0.5),
        *,
        to_xy: tuple[float, float] = (0, 0.5),
        **kwargs: Any,
    ) -> LinkLayer:
        """Draw a line to another axes or table; see `mpltablekit.add_connection`."""
        from . import links

        return links.add_connection(self, to, axes, xy, to_xy=to_xy, **kwargs)


@dataclass(frozen=True, eq=False)
class _Titles(Selection):
    """All title rows, which also select title rows by label: ``t.titles["A"]``."""

    def __getitem__(self, key: Any) -> Selection:
        selection = Selection._of(keys.titles(self.spec, key), self.table)
        return selection
