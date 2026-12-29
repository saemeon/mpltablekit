# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Before 1.0, a minor release can break the API.

## [Unreleased]

## [0.6.0] - 2026-12-29

Words with a look of their own inside one text, and padding on each side of a cell.
Code written for 0.5 runs without changes; the end of a rule, the place of footnote
marks and the points under "Changed" can alter the look of a table.

### Added

- Words with a look of their own in one cell: `set(text=[("Note:", {"color": "C3"}),
  " estimate"])`. The title, subtitle, notes and source of `t.frame`, `span` and
  `TextLayer` take such a list too. The text can be turned.
- Padding on one side of a cell: `set(pad_left=, pad_right=, pad_top=, pad_bottom=)`,
  in em as `pad`. A row grows to fit the pads above and below.

### Changed

- The frame (`t.frame`, `add_note`, the footnote list) is drawn by
  [mplfigurekit](https://github.com/saemeon/mplfigurekit), a new dependency. Its
  interface and its look stay.
- `get_text()` of a wrapped text of the frame gives the text as set, without the line
  breaks of the drawing.
- A text of the frame has its place after the first draw or layout, not at once.
- `loc` alone decides the place of a frame text; `ha` and `va` among its text properties
  no longer move it.
- `set` warns if `edgecolor`, `linewidth` or `linestyle` draws nothing because the edges
  of all selected cells are hidden, as with a header style.
- `color("auto")` also sets the row labels and header cells of a selection that has
  body cells.

### Fixed

- A table with footnotes and `tight_layout` or the constrained layout: the first
  layout measured the marks at the corner of the figure and left an empty strip.
- `add_footnote` on a label over several columns draws one mark, after the label, not
  one in each column.
- `add_footnote` on a text of several lines puts the mark after the last word.
- `add_footnote` on a turned text puts the mark at the end of its last line, also for
  a text that runs down or has several lines.
- `rule` ends at the edges of its cells, not half its width past them. Pass
  `solid_capstyle="projecting"` for the old look.
- No light line of one pixel between two filled cells whose common edge is at half a
  pixel.
- `span(ha="left")` and `span(ha="right")` keep a `pad` set on the cells.

## [0.5.0] - 2026-12-29

You choose which columns get the width that is left over. Code written for 0.4
runs without changes, and its tables look the same.

### Added

- `table(spare_width=...)`: "columns" gives the width that is left over to the data
  columns, as before; "labels" makes each data column as wide as its texts and gives
  the rest to the row labels; "wrapped" gives the rest to the columns with a wrapped
  text. With "labels" and "wrapped", a wrapped text breaks only if it has no room
  on one line, and a header label over several columns widens them if it needs more
  than all of them. In a list, the first one that the table has counts:
  `["wrapped", "labels"]` takes the wrapped texts if there are any, else the labels.
- `table(min_col_width=...)`: with "labels" and "wrapped", a least width for the data
  columns, in em, as far as there is room.

## [0.4.0] - 2026-12-29

Themes of your own and two new built-in ones, texts that wrap or turn in their
cells, bars beside the numbers, one colour scale for several verbs, four more
charts for cells, and subtitles and captions. Code written for 0.3 runs without
changes; three points under "Changed" can alter the look of a table.

### Added

- `Theme`: a theme of your own for `table(theme=...)`, with header and row
  styles, font size, number formats, alignment and a `style` function for the
  rest. The `style` function runs again when a row is inserted, so a styled
  theme does not stop the `insert_*` verbs. `report_theme` is the theme
  "report" as an object, and `register_theme` gives a theme a name.
- Two more themes: "minimal" (`minimal_theme`), with thin lines between the rows,
  and "striped" (`striped_theme`), with every other row shaded.
- `set(max_lines=n)` cuts a text at the width of its cells after `n` lines, with
  an ellipsis.
- `data_bars(in_layout=True)` draws each bar beside its number, not under it, and
  the column makes room for both; `loc` and `width` place and size the bars.
- `data_bars` and `icons` take a `cmap` and a `norm`, as `heat` does. The same
  norm in several verbs or tables gives one colour scale, and the `mappable` of
  each layer group makes the colorbar.
- `RowStyle(group_props=...)`: in the "columns" mode, each outer row label over all
  rows of its group, e.g. turned with `{"rotation": 90}`.
- `t.frame.set_subtitle` writes a subtitle, and `t.frame.set_title(side="below")`
  puts the title under the table as a caption.
- Four charts for cells: `cell_interval` (an estimate with its interval),
  `cell_dumbbell` (two joined dots), `cell_hist` and `cell_donut`.
- `two_line` writes a second, smaller line under the text of each cell.
- `Selection.inset(width, height, loc)` selects a part of each cell, so a verb
  draws at an edge or in a corner.

### Changed

- `set(wrap=True)` breaks a text at the width of its cells, and the row grows.
  Before, matplotlib wrapped it at the edge of the figure.
- A row grows to fit a rotated text (`set(rotation=90)`), in the header and in
  every other row, and the text is centred on the box around it.
- With the automatic font size, a table with a rotated or wrapped text shares its
  width by what each column needs, not equally, so the font stays larger.

### Fixed

- `heat` with a norm without limits (`Normalize()`) sets them from all its
  values. Before, they came from the first value alone.
- The automatic font size no longer shrinks from 10 to 9 points for some row
  labels that fit their column: a rounding error made them look too wide.

## [0.3.1] - 2026-12-21

### Fixed

- The warning that a table does not fit its box appears only when the figure is
  saved (also for a notebook) or drawn in a window. Before, a draw that only
  measures, e.g. `fig.canvas.draw()` before the figure gets its size, gave a
  false warning.
- `align_decimals` measures the texts again after the automatic font size has
  shrunk them. With matplotlib 3.11 the marks were up to 2.5 pixels apart.
- The package requires matplotlib 3.10 or newer. 0.3.0 did not say so, and
  drawing a table failed with an older version.

## [0.3.0] - 2026-12-21

The package has a new name, `mpltablekit`, and plain verbs return the selection,
so they chain. New: a report theme and number formats, content that makes room
for itself in a cell, rows inserted after the table is drawn, a title, notes and
a source around the table, and your own functions on cells with `map` and
`apply`.

### Added

- `align_decimals(sel, decimal=".")` lines up the numbers of each column on
  their decimal marks. Stars, a percent sign or parentheses do not move the
  digits, and the column grows to fit. It is measured at each draw.
- `color(sel, "auto")` makes each text white or dark, whichever contrasts more
  with the fill of its cell: `t.body.heat().color("auto")`.
- `outline("circle", inside=True)` draws the circle in the cell, not around it,
  so it stays in a wide cell. `selection_transform` and `PatchLayer` take
  `square="inside"` for the same box.
- `Table.body` selects every body cell, as `t.loc[:, :]`.
- The `Selection` and `Table` methods show the parameters of their functions, in
  editors and in `help`; before, they showed `*args, **kwargs`.
- `Selection.map(func, na_action=None)`: as `Series.map`, `func` gets each
  cell's value (the label of a header or row-label cell) and returns a
  `matplotlib.offsetbox` box, drawn in the cell as `CellContent`, or None to
  leave the cell. With `pass_cell=True`, `func` gets the cell, a selection of
  one cell, and acts on it with the verbs. Missing values are passed too, as in
  pandas; `na_action="ignore"` skips them. A method only: there is no `mtk.map`.
- `apply(sel, func, axis=0, **kwargs)`: calls `func` on each column (0), each
  row (1) or the whole selection (None), as `Styler.apply`, but with a
  `Selection`, so `func` can use every verb: `sel.apply(mtk.data_bars)` gives
  each column its own scale.
- `add_content(sel, box)`: draws a `matplotlib.offsetbox` box in a cell in place
  of its text and returns the `CellContent` layer.

- Row structure verbs, so a plain row index needs no fillers or title levels.
  `indent(sel, steps=1)` changes the indent level of the selected rows
  (relative, never below 0) at any time; without a row style one step is
  1 em and the labels are left-aligned. `insert_title_row(sel, text,
  where="above")` and `insert_empty_row(sel, where="above", height=1.0,
  key=None)`
  insert one row above the first selected row, or below the last, and return
  the new row as a `Selection`. An inserted title is bold in every row style
  unless the style sets `fontweight`. An inserted empty row with a `key` is
  reached by `t.rows[key]`, e.g. a chart row. The table draws its grid again with the
  arguments of `table`, so insert rows before you style the table: after a
  `Selection.set`, a layer or an `align_*` call they raise `RuntimeError`,
  and a selection taken before an insert raises `ValueError` when used.
  `t.loc`, `t.iloc` and `t.data` do not change. All three are also
  `Selection` methods. A row MultiIndex draws as before.

- Content layers: a layer in the table layout makes room for itself, as a
  cell text does. `Layer.set_in_layout(True)` puts a layer in the layout;
  at each layout the table asks it for `get_required_width(renderer)` (a
  layer on one column) and `get_required_height(renderer, width)` (a layer on
  one row), in display units. A content layer hides the text of its cells and
  draws at the new band `CONTENT_ZORDER` (2.51, under `span`);
  `Selection.set(text=...)` on such a cell raises `ValueError`. `TextLayer`
  and `ImageLayer` take `in_layout=`: a text sizes its row and column as a
  cell text of the same string and font; an image that keeps its aspect
  widens its column to the image at the set row height. `images` takes
  `in_layout=` too, so an image replaces the cell text without
  `formats={col: ""}`. A wrapped plottable table refuses content layers.

- `CellContent(selection, box, *, xy=None, box_alignment=None, fontsize=None,
  in_layout=True, **props)`: a content layer of matplotlib's `offsetbox`
  (`TextArea`, `OffsetImage`, `DrawingArea`, packed by `HPacker` and
  `VPacker`), placed with an `AnnotationBbox` on `selection.transform`. It
  draws a value over a muted change, an icon beside a text or an image
  beside a text in one cell, and makes room for the box. By default the box
  sits where the cell text would, by the text's alignment and padding. Its
  texts follow the cell font size, also the auto font size, which counts the
  box width: a size in the box is read at matplotlib's default font size and
  scales with the cell font, as do a packer's `pad` and `sep`. `fontsize=`
  fixes the size instead.
- `icons` and `delta_arrows` take `in_layout=`: the mark and a copy of the
  cell text form a `CellContent`, so the column makes room for both. The
  default (`False`) draws as before. The copy takes the text, colour and
  font when the verb is called, so style the cells first: after
  `in_layout=True`, a `Selection.set` text key on a marked cell (also
  `bold`, `italic`, `color`) raises `ValueError`, except `ha` and
  `fontsize`, which the copy follows. `align="edge"` (with `in_layout=True`)
  puts the mark at the padded cell edge and the text at its own alignment
  in the rest of the cell, so the marks of a column line up; the column
  makes the same room. The default `align="text"` keeps the mark beside the
  text.

- `table(theme="report")`: a named set of defaults for a finished report
  table. Booktabs rules; `fmt_number` on number columns (integers with 0
  decimals, floats with the fewest decimals up to 2 that show every value);
  an en dash for missing values; numbers right-aligned and text left-aligned
  in the body, the label columns and the header cells over one column; the
  index names in the corner cells. A column of whole numbers from 1900 to 2100
  holds years: no thousands separator. Arguments passed to `table` win over the
  theme for what they set. Without `theme`, the output is unchanged.
- `fmt_number` and `fmt_percent` return functions that write a value with
  fixed decimals, a thousands separator, an optional plus sign and a true
  minus sign (from `rcParams["axes.unicode_minus"]`). A value that rounds to
  zero has no sign. Use them in `formats` of `table`, or with
  `Selection.set(text=...)` for a format per row. Their `na_rep` gives
  missing values a symbol.
- `table(na_rep=)` gives the text of missing body values, as in
  `Styler.format`.
- Short text verbs `bold`, `italic` and `color`, as functions and `Selection`
  methods: shortcuts for `set(fontweight=)`, `set(fontstyle=)` and
  `set(color=)`. Each takes a value, a mapping of cell values (a missing key
  leaves the cell unchanged) or a function of the cell value, and returns the
  selection. They take `na_action` and `pass_cell`, as `set`:
  `row.color("red", na_action="ignore")` colours the cells with a value.
  `bold(False)` and `italic(False)` undo.
- `mtk.ratings` (and `Selection.ratings`) shows each cell's number as a row
  of symbols, e.g. ★★★☆☆, with whole, half or finer steps; with `scale=1`, one
  symbol per level (○◐●). `mtk.status` (and `Selection.status`) marks each
  cell by its category with a symbol and a colour before its word, or the
  symbol alone. Both write the cell text, so the column fits the symbols.
- `Cells`, the selection engine's set of drawn cells, is public;
  `Selection` is a `Cells` bound to a drawn table. `TableSpec` is documented
  with its members.
- `Cells.rects()` gives the selected cells as disjoint rectangles
  `(row_start, row_stop, col_start, col_stop)`: 0-based, half-open drawn
  positions, in reading order of their top-left cells. Unlike `blocks()`, a
  title or empty row without a selected cell splits a rectangle.
- `GridLike`, the protocol through which the selection engine reads a grid:
  `index`, `columns`, `drawn_rows`, `drawn_cols` and `title_labels`. The
  selectors work on any object with these members. `TableSpec.title_labels`
  gives the label of each title row, from the top.
- Verb toolkit: what the built-in verbs use, so a verb of your own is equal
  to a built-in one. `Selection.split(per)` (from `Cells`) gives the parts a
  verb draws one shape on: blocks, cells or the whole box. `refuse_per(verb,
  props)` raises `TypeError` for a verb that takes no `per=`.
  `Selection.get_table()`, `get_axes()` and `get_figure()` give the drawn
  table, its axes and its root figure, and raise `ValueError` on an unbound
  selection.
- The drawing-order bands are public: `FILL_ZORDER`, `TABLE_ZORDER`,
  `SPAN_ZORDER`, `HEADER_RULE_ZORDER`, `OUTLINE_ZORDER` and `TEXT_ZORDER`.

- `Table.layers`: the layers on a table, in the order added, as a
  `LayerGroup`. `t.layers[-1]` is the last layer, `t.layers["shade"]` the
  layers of `shade`. A layer joins it when made and leaves it when removed.
- `LayerGroup` is a live sequence of layers: `len`, iteration, `g[i]`,
  `g[i:j]`, `g[label]` (the outermost layers with that label), `labels`,
  `add(layer)`. Each layer knows its group as `parent`; groups nest.
- `Layer.label` with `set_label` and `get_label`, and a `label` keyword in
  `Layer` and `LayerGroup`. Every verb labels its layer with its name; parts
  get role labels (`span`: "box", "text"; `add_bracket`: "line", "text";
  `data_bars`: "bars", "zero_lines").
- `Layer.update_positions()`, called by the table after each layout: a layer
  whose artists do not follow `selection.transform` places them again there.
- `ImageLayer(selection, image, *, pad=0, aspect="equal", **props)` draws an
  image (an array, a PIL image or the path of an image file) on the box of a
  selection, labelled "image". With `aspect="equal"` it keeps its aspect
  ratio, centred; with `"auto"` it fills the box. It sits above the cell fills
  and below the cell edges and texts, follows the cells and leaves the axes
  limits as they are.
- `images(selection, mapping, *, pad=0, aspect="equal", **props)` and
  `Selection.images` draw one image in each cell, chosen by the cell's value
  from a dict, a Series or a function, as `Series.map` takes it. Its layer is
  a `LayerGroup` labelled "images".
- Gallery example "Images in cells".
- `Selection.layers`: the layers of the table whose selection shares at least
  one cell with the selection, as a view of `Table.layers`, e.g.
  `t.loc["x", :].layers.remove()` or `sel.layers["heat"][-1].mappable`.
- `heat(..., colorbar=False)`: True draws a colour bar of the scale beside the
  table's axes; a dict draws it with these `Figure.colorbar` keywords.

- `align_columns(t, to, edges=None, *, side=None, pad=4)` places each data
  column of a table between two edges, and `align_rows(t, to, centers=None,
  *, side=None, pad=4)` centres each data row on a value (also as `Table`
  methods). The values are in any coordinate system `to`: the data of an axes
  (numbers, dates or categories, converted by the axis), the drawn columns or
  rows of another table, or a matplotlib transform such as `fig.transFigure`.
  `side` places the table below, above, left or right of the axes or table.
  `align_below` and `align_beside` are shorthands of them.

- `Selection.set` takes a function for any property: it is called once per
  cell with the cell's value, as `DataFrame.map`, and None leaves the cell
  unchanged. On a selection with body cells it runs on the body cells only;
  on a selection of header, label or title cells only, on their labels.
  The function gets missing values too, as in pandas; `na_action="ignore"`
  skips the cells without a value, for a function and for a plain value. With `pass_cell=True` each function gets the
  cell as a `Selection` of one cell instead of its value.
- `Selection.texts` gives the text of each cell as drawn (after `formats`;
  a spanning label for each cell it covers), and `Cells.regions` the region
  of each cell's row and column. `Selection.value`, `Selection.text` and
  `Cells.region` give the one item of a selection of one cell, as
  `Series.item`, and raise `ValueError` on any other selection.

- `Table.frame`, a `Frame`: what surrounds the grid. `set_title` (bold,
  left, above the table), `add_note` (above or below) and `set_source` (always
  the last line); `title`, `notes`, `footnotes` (the list of `add_footnote`)
  and `source` give the layers. Notes, the footnote list and the source wrap
  at the drawn width of the table, at each draw (`wrap=False` turns this
  off); the title wraps with `wrap=True`.

### Changed

- `outline(color=...)` sets the colour of the edge only; before, it also filled
  the box. Give `facecolor` for a fill.
- The texts of the cells under an opaque `span` are not drawn, so a PDF or SVG
  no longer holds them. The cells keep their room, and `Selection.texts` still
  gives the texts.
- **Breaking:** the package is renamed from `mpltablelayers` to `mpltablekit`,
  imported as `import mpltablekit as mtk`. Install `mpltablekit` and change the
  import; the public names are the same. The old name is no longer on PyPI. The
  gids of the drawn parts start with `mtk-` instead of `mtl-`.
- **Breaking:** a plain verb returns the selection it was called on, so verbs
  chain: `t.loc[...].shade().outline()`. This holds for `shade`, `outline`,
  `rule`, `span`, `heat`, `annotate`, `data_bars`, `icons`, `delta_arrows`,
  `images`, the `highlight_*` verbs and `map_cells`, as functions and as
  `Selection` methods. An `add_*` verb still returns what it adds (its `Axes`
  or its layer). Migration: replace `layer = sel.shade()` with
  `layer = sel.shade().layers[-1]`, or `t.layers["shade"][-1]`; for a colour
  bar, `heat(colorbar=True)` or `sel.layers["heat"][-1].mappable`.
- **Breaking:** `map_cells` calls the layer on missing values too
  (`na_action=None`), as `DataFrame.map`; before, it skipped them. Pass
  `na_action="ignore"` for the old behaviour. On a selection with body cells it
  still skips the header and label cells; on header or label cells alone it now
  draws a layer on each.
- With a fixed font size, each data column is at least as wide as its texts
  need, and the columns that need less share the rest of the box equally.
  Before, a column that needed more than an equal share widened the table past
  its box; matplotlib then shrank every column and the texts overlapped. A
  width set with `set(width=)` still wins. If the texts need more than the box,
  a `UserWarning` at the draw names the widest columns. With the auto font
  size the columns share the box equally, as before.

- Notes above the table (`add_note(side="above")`) stack upwards in the order
  added; before, they overlapped. A frame title sits above them.
- The footnote list of `add_footnote` wraps at the table width.
- `Selection.values` gives a value for every cell, not only body cells: a
  header cell over a data column gives the column label at its level, a
  row-label cell the row label at its level (with one label column, the
  row's own label), a title-row cell its title. A corner cell and a cell of
  an empty row or column still give None. `heat`, `data_bars`, `icons`,
  `delta_arrows`, `images` and `map_cells` still draw by the data values of
  body cells only.
- `align_below` and `align_beside` without `col_edges` or `row_centers` take
  the defaults from the axis: the positions of its categories, or the centres
  of the bars drawn along it (column edges halfway between them). On an axis
  of numbers or dates without such bars, the layout raises a `ValueError`;
  before, the default assumed categories at 0, 1, ..., n - 1 and was wrong
  without a warning on a date axis.
- The layer of `data_bars` is a plain `LayerGroup`: `group["bars"]` and
  `group["zero_lines"]` replace the attributes `bars` and `zero_lines`.
- `LayerGroup.artists` and `LayerGroup.layers` are computed on each access, so
  a layer removed from a group leaves it.
- Round and region outlines, notes below the table and the axes of
  `add_row_axes` and `add_column_axes` are refit by `update_positions`; a
  removed layer is no longer refit.
- `Layer(selection, artists)` adds an artist that is in no figure yet to the
  table's axes, unclipped, as the other layers do. Before, it took only
  artists already added.

- The docs follow one model: draw a table, select cells, say what happens to
  them. The gallery has nine sections in that order (page addresses changed), the
  API reference is grouped by it, and the page "What is supported" is gone.

### Removed

- The pandas Styler import: `table` takes a DataFrame and raises `TypeError` for
  a Styler, and `read_styler`, `StyledTable`, `CellStyle` and the extra
  `styler` are gone. Draw `styler.data`, and give the texts with `formats=` and
  the look with `Selection.set`, `map`, `heat`, `data_bars` and `highlight_*`.

### Fixed

- `add_row_axes` and `add_column_axes` with a negative `pad` no longer raise
  `LinAlgError` when the pad leaves the cells without height before the first
  layout, e.g. `pad=(0, -6)` on one row at some figure dpi.
- `span` takes the font of the text it covers (weight, slant and family), not
  only its colour and size. Over a spanning header label or a title text it takes
  the text and look of that label and covers it; before, the label of the table
  showed through in its old look. Such labels now draw at z-order
  2.51 (`CONTENT_ZORDER`), not 3.

## [0.2.0] - 2026-12-18

### Added

- `t.rows`, `t.loc` and `t.labels` select an empty row by the key it had in
  the index, e.g. `t.rows["_chart"]` or `t.loc[("_", None)]`. A label, or a
  list of labels, selects every drawn row with that key, data rows and empty
  rows, in drawn order. `RowLayout.empty_index` keeps the keys of the empty
  rows.
- `t.loc`, `t.rows` and `t.labels` take what the row position of pandas'
  `.loc` takes: a boolean mask, a function of `t.data` and a `pd.col`
  expression (pandas 3), e.g. `t.loc[pd.col("Q4") > 10, "Q4"]`. In the column
  position, `t.loc` and `t.header` take a function of `t.data`, e.g.
  `t.loc[:, lambda d: d.columns.str.startswith("Q")]`. `t.iloc` calls a
  function with `t.data`, as pandas does.
- `Selection.where(cond)` keeps the selected cells that meet a condition, as
  pandas' `where`: a `pd.col` expression or boolean Series keeps whole rows, a
  boolean DataFrame keeps single cells, a function returns either. Unlike
  pandas, a `pd.col` of a top level of MultiIndex columns raises an error
  instead of selecting nothing.
- Gallery example "Selections by condition".
- In the row position of `t.loc`, `t.rows`, `t.labels` and in `Selection.where`,
  a `pd.col` name is a data column or a row-index level, as `DataFrame.query`
  resolves names, e.g. `t.loc[pd.col("region") == "North"]`. A name that is
  both raises an error. Unnamed levels are `0`, `1`, ....
- In the column position of `t.loc` and in `t.header`, a `pd.col` name is a
  column level, e.g. `t.header[:, pd.col("year") == "2026"]`.
- Set operations on selections of the same table, as on `pandas.Index`: `a | b`,
  `a & b` and `a - b`. The result may have gaps.
- `t.titles[key]` selects title rows by their labels: a label, a list, a mask or
  a function of the labels.
- `t.header` takes the name of a column level for a header row, e.g.
  `t.header["year", :]`, if the header has one row per column level.
- `t.labels[rows, level]` selects the label cells of one row level, by int or
  name: with one label column per level, that column; with one label column,
  the rows whose own label is of that level.
- `Selection.iter_cells()` yields each selected cell as a selection of one cell
  of the same table, in reading order (row by row, from the left).
- Gallery example "Levels and set operations".
- Gallery section "Annotations per cell" in "Selections by condition".
- Each verb's docstring states its natural mode: per cell, per group, or
  switchable with `per=`.
- `map_cells(..., na_action=)`, as pandas' `DataFrame.map`: `"ignore"` (the
  default) skips the cells without a value, `None` makes a layer on them too.
- A test runs each gallery example cell by cell, as sphinx-gallery does, and
  fails if a later `# %%` cell changes a figure saved before (the change would
  not show on the page) or a cell saves an empty figure.
- Tests of brackets, braces and badges on plottable tables.
- Row heights and column widths are kept in em of the table's font size and
  laid out at each draw. Without `bbox`, rows keep their height in points when
  the figure or the axes changes size; with `bbox`, rows stretch to fill the box
  and keep their ratios. A row with a text of several lines (a label, a cell
  text, a header label) grows to fit it.
- `Selection.set(width=...)` fixes the width of whole columns, in em; it stays
  when the figure changes size. `mtl.table(..., label_width=...)` does the same
  for the row-label columns.

- An optional extra `mpltablelayers[styler]` installs jinja2, which pandas
  needs for `df.style`.
- `Selection.set` sets cell properties on any selection, header and title rows
  included: cell keys (`facecolor`, `edgecolor`, `linewidth`, `visible_edges`,
  `pad`, ...), any text property (`color`, `fontweight`, `ha`, `va`, `visible`,
  ...) and `height`, a multiple of the default row height for whole rows.
  `va="top"` and `"bottom"` place a text a quarter of its font size from the
  edge, on matplotlib and blume tables. A text over several cells (a spanning
  header label, a title text) counts as the text of each cell it covers, so
  `set` reaches it without a gid. `visible=False` hides header or label texts.
- `Table.titles` selects the title rows, title texts included, so
  `t.titles.set(height=1.4, ha="left", va="top", pad=0.2)` sets their height,
  alignment and padding. `RowStyle.title_props` takes the same keys.
- `Table.align_below`, `Table.align_beside` and `Table.plot_column`, so every
  public function on a selection or a table is also a method of the same name.
- Two plot functions for `plot_column`: `cell_winloss` draws a win/loss strip
  (a bar up per win, down per loss, none for a draw) from a sequence of
  results, and `cell_bullet` draws a bullet chart: a value bar, a target mark
  (one for all rows, or per cell as a `(value, target)` pair) and optional
  background ranges.
- `mtl.data_bars` (and `Selection.data_bars`) draws a bar inside each cell, its
  length by the cell's value, on one scale for the whole selection; negative
  values draw left of a zero line, and cells without a number get no bar.
- `mtl.highlight_max`, `highlight_min`, `highlight_between` and
  `highlight_null` (and the `Selection` methods of the same name) shade the
  cells whose value meets a condition, as pandas' `Styler` methods of the same
  name: `axis=0` per column, `1` per row, `None` over the whole selection; ties
  are all shaded. Keyword arguments go to the patch, so `edgecolor=...,
  fill=False` draws an outline.
- `mtl.icons` (and `Selection.icons`) draws an icon in each cell, chosen
  by thresholds; `mtl.delta_arrows` draws ▲ or ▼ by the sign of the value.
- `add_bracket` (and `Selection.add_bracket`): a square bracket or a curly brace
  along one side of a selection, with an optional label, at the selection's edge
  or in the table margin (`outside=True`). Depth and gaps are in points; a
  brace's curls keep their size when the table is resized.
- `add_badge` (and `Selection.add_badge`): small boxed text next to a selection,
  or inside it with a negative `offset`, in points.
- `add_footnote` and `Selection.add_footnote`: a mark (number, letter or
  symbol) right after a cell's drawn text, on body, header or label cells, and
  the notes listed below the table, numbered in reading order; the same note
  keeps one mark.
- `HeaderStyle(vertical_lines="labels")` draws a line left of each header
  cell with a label, in that cell only: no line left of a blank repeat
  (`span="blank"`) and none through an empty cell under a label.
- `add_connection` ends at the cells of another table: `to` takes a selection
  of any table in the same figure, and `to_xy` a point in its coordinates
  (default `(0, 0.5)`, the left middle), e.g.
  `left.loc["Plums", :].add_connection(right.labels["Plums"])`. The line
  follows both tables. Calls to a data point of an axes are unchanged.

### Changed

- Python 3.11 or later and pandas 3.0 or later (was Python 3.10 and any pandas), so
  `pd.col` expressions work for every user.

- A layer that draws only an edge now draws above the cell borders, the spans
  and the header rules, so its colour shows without a negative `pad`: `outline`,
  `rule`, a `highlight_*` with `fill=False` and any `PatchLayer` without fill
  (`fill=False` or a transparent `facecolor`). Filled patches (`shade`, `heat`,
  filled highlights) stay below the cell borders and texts. Give `zorder` for
  the old order.
- `annotate` and `add_badge` take `per=`, as `shade`: one text per block of
  adjacent cells (the default), per cell, or on the box. On a selection with
  gaps the default is now one per block instead of one on the box; use
  `per="box"` for the old result. A rectangular selection draws as before.
- `span` and `add_bracket` raise a `TypeError` that names `per=` when given
  it, instead of an `AttributeError` from matplotlib.
- `shade`, `outline` and `rule` take `per=`: `"block"` (the default) draws one
  shape per rectangular block of adjacent selected cells, `"cell"` one per
  cell, `"box"` one over the box of the selection, gaps included (the old
  behaviour). `outline(per="region")` draws one outline along the outer border
  of the cells, with steps. A rectangular selection is one block, so it looks
  as before; a selection with gaps, e.g. `t.loc[["a", "c"]]`, now gets a shape
  per block instead of one box over the rows between. With several shapes, the
  result is a `LayerGroup`. Title and empty rows do not split a block. `span`
  raises on a selection of several blocks.
- The docs lead with selections (`loc`, `pd.col`, `where`, layers, `set`). The
  pandas Styler moved to a short page, "Import a pandas Styler" (what a table
  reads and leaves out), and its gallery section to the end; the coloured
  header groups example formats with `formats=` and `set`, not a Styler.
- The gallery example on selections with gaps uses `shade(per="cell")`.
- The highlight family (`highlight_max`, `highlight_min`, `highlight_between`,
  `highlight_null`) is `Selection.where` with a condition and one patch per
  cell; the cells it shades are unchanged.

- A row-label cell pads its text by 0.5 em on each side, in the text placement
  and in the fitted width of a label column; `Selection.set(pad=...)` still
  overrides it.
  Before, it kept matplotlib's pad of 10 % of the cell width, so a short label
  touched the cell edges and a long one got a wide margin.
- An empty row at the end of the data (no drawn label and no values, e.g.
  `("_", None)` or `""`) is now drawn as an empty row below the last row; before,
  it was left out. Select it with `t.cells[-1, :]`, make it taller with
  `set(height=...)` and draw a chart in it with `add_row_axes`. A header style's
  bottom rule runs below it.
- Drawn output of most tables changes with the sizes laid out at each draw:
  - The row-label columns fit their texts, also under the auto font size, and
    shrink as well as grow; the data columns share the rest of the axes (or
    `bbox`) width. Before, every column got the same share, and with a fixed
    font size the label columns only grew, past the axes or at the cost of the
    data columns.
  - A row is 1.2 em of the table's font size high: 13.2 pt at `fontsize=11`
    (before 12 pt, whatever the font size). Tables with `bbox` keep their row
    heights, which the box sets.
  - With the auto font size, the font size starts from 10 pt at each draw, so
    it grows back when the figure gets wider.
- `pad` (`Selection.set`, `HeaderStyle`, `RowStyle.title_props`) is in em of the
  cell's font size, not a fraction of the cell width. A title text uses it as a
  distance from the cell edge, whatever the column width.
- `set(height=...)` is a least height: a row with a text of several lines is at
  least as high as that text needs.
- `RowStyle.label_space` is added at each draw, to the width the labels need.
- Cell sizes set directly (`cell.set_width`, `cell.set_height`,
  `t.artist.scale`) are replaced at the next draw; use `Selection.set(width=...,
  height=...)`. `t.artist.auto_set_column_width` still works.

- `add_axes`, `add_row_axes` and `add_column_axes` (and their `Selection`
  methods) return an axes with the axis off: no axis lines, ticks, tick labels
  or grid, also under a style that sets them in rcParams. Pass
  `axis_off=False` for a normal axes.
- `align_below` places the table below the tick labels and the label of the x
  axis, and `align_beside` beyond those of the y axis on its side, measured at
  each draw, so long or rotated labels and later layout changes no longer
  overlap the table. `pad` is now the space from the labels (or from the spine
  if the axis has none there), in points.
- `HeaderStyle`, `RowStyle` and the Styler route apply their settings through
  `Selection.set`. `RowStyle.empty_row_height` sets the row to a multiple of the
  default row height.
- `add_patch` is now `outline` (also `Selection.outline`): it draws a shape
  around the cells, while matplotlib's `Axes.add_patch` adds a patch you made.
- With a header style, `mtl.table` breaks the header spans by
  `breaks_frequency` and `breaks_empty_labels` by default, for a DataFrame and a
  Styler: "2025" above quarters stops at a column of the year itself or of
  months. This changes drawn headers. The new keyword `breaks` changes the rules;
  `breaks=[]` turns them off.

### Fixed

- A function key in `t.loc`, `t.iloc`, `t.rows`, `t.header` or `t.labels` was
  called with a frame of cell positions, not the data, so it selected the wrong
  cells or none, silently. A `pd.col` expression in the column position, and one on a
  top level of MultiIndex columns, now raises an error.

- With a pad in em (`set(pad=...)`), the auto font size no longer shrinks a
  table to 1 pt: the required width of such a cell was in pixels, not in table
  coordinates.
- Without `bbox`, rows no longer get squashed when the figure or the axes gets
  lower.
- `set(height=...)` after `align_below` or `align_beside` takes the base row
  height of the table, not that of a moved cell; both functions follow later
  changes of row heights and label widths.

- `vertical_lines="all"` and `"groups"` draw one line per column: before, a
  top-level line and a lower-level line at the same column overlapped and
  looked darker.
- The error for a row key with an empty outer label, e.g. `("", "Row 1")`,
  names the key to write for a plain row above the first title:
  `("Row 1", None)`.
- Styler CSS on a header label that spans several columns (e.g. a text colour
  from `map_index`) now reaches the drawn label; before, it set the empty cell
  texts under it.
- Notes below a table (`add_note`, and the note list of `add_footnote`) stack
  in the order they were added; before, two `add_note(side="below")` calls
  drew over each other.
- `add_row_axes` and `add_column_axes` (also `sel.add_row_axes()`,
  `sel.add_column_axes()`): an axes over cells whose x (y) data positions are the
  cell centres, so a line or bars line up with the columns (rows) of the table.
- `add_color_key` (also `sel.add_color_key()`): a swatch beside each cell in the
  colours of a chart's lines, bars or markers.
- `add_connection` (also `sel.add_connection()`): a line from a cell to a data point of another
  axes, which follows both on resize.

## [0.1.1] - 2026-12-18

### Changed

- A table or layer whose artist is in no axes or figure raises a clear
  `ValueError`; before, it failed later with an `AttributeError` on `None`.
- With a fixed font size, the row-label columns of `mtl.table` grow to fit their
  labels, indents included; before, long labels such as "Mountain bikes" were
  clipped. A column only grows; with the auto font size, nothing changes.
- An empty row such as `("_", None)` no longer turns whole-number columns into
  floats: a float column whose missing values were all in empty rows and whose
  other values are whole numbers is drawn, and kept in `Table.data`, as int64.
  Before, the table showed "412.0".
- `mtl.table` without `header=` draws a header of several levels (a column
  MultiIndex) as `boxed`, with the cell edges of the back end, so each upper
  label spans its columns once; before, it repeated in every cell. Its header
  texts are centred, and the top-left corner cell has no box. Flat columns look
  as before.

## [0.1.0] - 2026-12-18

First release.

### Added

- `mtl.table` draws a DataFrame or a pandas Styler as a matplotlib table and
  returns a `Table` object.
- Selections: `Table.loc` (data labels), `Table.iloc` (data positions) and
  `Table.cells` (drawn positions) give a `Selection`. A selection has a live
  `transform`, so plain matplotlib artists follow the cells.
- Header styles: multi-level headers from a column MultiIndex, with the presets
  `plain_header`, `booktabs`, `boxed` and `grouped`, header expanders for
  Period, datetime, interval and split-text columns (`expand_*`), and break
  rules (`breaks_*`).
- Row styles: row labels from the index, as an indent in em (`indented_rows`),
  as title rows (`title_rows`) or as label columns (`label_columns`).
- Styler reader: `read_styler` and `mtl.table(styler)` take background colours,
  bold, italic, text colour, alignment, display text and hidden rows and
  columns from a pandas Styler.
- Layers: `shade`, `span`, `add_patch`, `rule`, `heat`, `annotate`, `add_note`
  and `map_cells`, built on the base layers `PatchLayer`, `PathLayer`,
  `TextLayer`, `AxesLayer` and `LinkLayer`.
- Back ends: `mtl.table(..., backend="blume")` draws a blume table, and
  `Table.wrap` puts selections and layers (all but `span`) on a plottable table.
- Charts in cells: `add_axes` puts an axes over a cell or a span of cells, and
  `plot_column` draws one chart per cell of a column with a shared scale
  (`cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range`).
- Alignment: `align_below` places a table under an x axis with column edges in
  data units (dates too); `align_beside` places it next to horizontal bars.
- `Table.rows` selects whole drawn rows by the keys of the index, row-label
  columns included.
- `mtl.table(..., formats=)` sets the display text of each data column with a
  format string or a callable. For the columns it names, it wins over a Styler's
  formats. Missing values stay empty.
- `Table.artists` lists the artists that header styles, row styles and layers
  added, in drawing order (by zorder, then in the order added). Removed artists
  are left out; each access gives a new list.
- `mtl.__version__`.
- Type information (`py.typed`).

### Changed

- Every public name is importable from the top level (`import mpltablelayers as
  mtl`); modules are internal.
- Licence: MIT.
- Python 3.10 or later.

### Removed

- The overlay helpers from before the table object, replaced by `mtl.table`,
  header and row styles and layers: `make_table`, `add_hierarchical_header`,
  `resolve_header_spans`, `apply_table_property`, `apply_table_cell_property`,
  `apply_table_row_property`, `apply_table_col_property`,
  `apply_table_range_property`, `add_table_multispan_cell`,
  `add_table_cell_annotation`, `add_table_arrow_annotation`,
  `add_plottable_multispan_cell`, `add_plottable_cell_annotation`, `SpanCell`
  and `CellEllipse`. `HeaderSpan` is now the span type of `HeaderLayout`.
- The dependency on interceptor-registry.

### Fixed

- `mtl.table(..., fontsize=)` turns the auto font size off, as `ax.table`
  users expect; before, one long text shrank every cell.
- `span` draws below the rules of a header style, so a span over a `booktabs`
  header keeps the top rule visible.
- A frame whose rows are all empty rows (e.g. repeated `""` labels without
  values) raises a clear error; before, its rows were left out of `Table.data`.
- `RowLayout.from_frame` reads `pd.NA` as a filler, so an empty row such as
  `("_", None)` works in a frame with nullable dtypes (e.g. `Int64`).
- `Table.loc[:, col]` and `Table.plot(col, ...)` work on a table whose rows
  have a MultiIndex; before, pandas 3 raised `InvalidIndexError`.

[Unreleased]: https://github.com/saemeon/mpltablekit/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/saemeon/mpltablekit/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/saemeon/mpltablekit/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/saemeon/mpltablekit/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/saemeon/mpltablekit/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/saemeon/mpltablekit/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/saemeon/mpltablekit/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/saemeon/mpltablekit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/saemeon/mpltablekit/releases/tag/v0.1.0
