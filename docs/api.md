# API reference

Every public name is importable from `mpltablekit`. The groups follow [the model](#the-model): draw a table, add rows, select cells, say what happens to them. A verb is a function and a method of the selection: `mtk.shade(sel)` is `sel.shade()`.

```{eval-rst}
.. currentmodule:: mpltablekit
```

## Draw a table

```{eval-rst}
.. autofunction:: table
.. autoclass:: Table
   :members: loc, iloc, cells, header, labels, frame, add_note, plot_column, plot, align_columns, align_rows, align_below, align_beside, wrap
```

### Themes

A theme is a set of defaults that `table` applies while it draws the table: `mtk.table(df, theme="report")` gives booktabs rules, numbers formatted and right-aligned by data type, text left-aligned, an en dash for missing values and the index name in the corner cell. An argument passed to `table` wins over the theme for what it sets; see the `theme` parameter of `table`.

Make your own theme with `Theme`, or as a variant of `report_theme` with `dataclasses.replace`. Its `style` function holds what the other fields do not cover, e.g. the colours of the header. Pass the theme to `table`, or give it a name with `register_theme`.

```{eval-rst}
.. autoclass:: Theme
.. autofunction:: register_theme
```

The built-in themes format and align the values alike; they differ in their look.

| Name | Theme | Look |
|---|---|---|
| `"report"` | `report_theme` | Rules above and below the header and below the body |
| `"minimal"` | `minimal_theme` | A grey header, thin grey lines between the rows |
| `"striped"` | `striped_theme` | A bold header over a rule, every other row shaded |

### Number formats

Functions that write a cell value as text, for `formats` of `table` and for `Selection.set(text=...)`.

```{eval-rst}
.. autofunction:: fmt_number
.. autofunction:: fmt_percent
```

## Add rows

A plain row index needs no fillers or title levels: `indent` sets the indent steps of selected rows, `insert_title_row` adds a title row and `insert_empty_row` an empty row, above the first selected row or below the last. They write the same row layout as a row MultiIndex gives, and that route stays.

`indent` changes no drawn row, so it works at any time. The two `insert_*` verbs change the drawn rows: the table draws its grid again with the arguments of `table`, so a theme and the styles follow the new rows. Insert rows first: after a `Selection.set` (also `bold`, `italic`, `color`), a layer or an `align_*` call they raise `RuntimeError`. A selection taken before an insert raises `ValueError` when used; select again. `t.loc`, `t.iloc` and `t.data` do not change; `t.cells` counts the new rows. Each `insert_*` verb returns the new row, e.g. `t.rows["Staff"].insert_title_row("Costs").insert_empty_row()`. An empty row with a `key` is selected by that key, as the empty rows of a row index: `t.iloc[-1].insert_empty_row("below", key="_chart")`, then `t.rows["_chart"].add_row_axes()`.

```{eval-rst}
.. autofunction:: insert_title_row
.. autofunction:: insert_empty_row
.. autofunction:: indent
```

## Select cells

Selections take conditions as pandas' `.loc` does: a boolean mask, a function of `t.data`, or in the row position a `pd.col` expression (pandas 3), e.g. `t.loc[pd.col("Q4") > 10, "Q4"]` or `t.loc[:, lambda d: d.columns.str.startswith("Q")]`. A key a selection cannot use raises an error.

Index levels count as names, where pandas has no answer. In the row position, `pd.col` names a data column or a row-index level, as `DataFrame.query` resolves names, e.g. `t.loc[pd.col("region") == "North"]`; a name that is both raises an error. In the column position of `t.loc` and in `t.header`, `pd.col` names a column level, e.g. `t.header[:, pd.col("year") == "2026"]`. Unnamed levels are `0`, `1`, .... `t.header` also takes a column level name for its header row (`t.header["year", :]`), and `t.labels` a row level, by int or name, for its label cells (`t.labels[:, "shop"]`).

```{eval-rst}
.. autoclass:: Selection
```

`t.body` is every body cell, as `t.loc[:, :]`, e.g. `t.body.heat()`.

```{eval-rst}
.. autoproperty:: Table.body
```

`t.rows[key]` selects whole drawn rows, row-label columns included, by keys as `.loc` takes for the rows. An empty row (a key without drawn label and values, e.g. `"_chart"` or `("_", None)`) is not in `t.data`, but `t.rows`, `t.loc` and `t.labels` reach it by its key.

```{eval-rst}
.. autoproperty:: Table.rows
```

`t.titles` selects the title rows that a row style or `insert_title_row` inserts, title texts included. `t.titles[key]` selects title rows by their labels, e.g. `t.titles["Fruit"]`.

```{eval-rst}
.. autoproperty:: Table.titles
```

`Selection.where` keeps the selected cells that meet a condition, as pandas' `where`. The result may have gaps; layers then draw one shape per cell.

Selections of the same table combine as `pandas.Index` does: `a | b` (cells of either), `a & b` (cells of both) and `a - b` (cells of `a` not in `b`). The result may have gaps.

```{eval-rst}
.. automethod:: Selection.where
```

`Selection.values` gives the value of each selected cell: the data value of a body cell, the column label of a header cell, the row label of a row-label cell and the title of a title-row cell. `Selection.texts` gives the text as drawn, and `Cells.regions` the region of each cell's row and column. On a selection of one cell, `value`, `text` and `region` give the one item, as pandas' `Series.item`. With `pass_cell=True`, the functions given to `set` get such a one-cell selection instead of the value.

```{eval-rst}
.. autoproperty:: Selection.values
.. autoproperty:: Selection.value
.. autoproperty:: Selection.texts
.. autoproperty:: Selection.text
```

## Change the cells

`Selection.set` sets the properties of the selected cells, their texts and their rows: cell edges and fills, text look and alignment, row heights and column widths. Header styles and row styles apply their settings through it. A property may be a function of the cell's value, as in pandas' `DataFrame.map`: `t.body.set(color=lambda v: "red" if v < 0 else None)`.

```{eval-rst}
.. automethod:: Selection.set
```

Long texts have three ways to fit: `t.header[:].set(rotation=90)` turns them and the row grows, `set(wrap=True)` breaks them at the column width, and `set(max_lines=1)` cuts them with an ellipsis. All three work in any row and column.

Words of one text can have a look of their own: `text` also takes a list of parts, where a part is a string, or a pair of a string and text properties. `t.loc["North", "Remark"].set(text=[("Note:", {"fontweight": "bold"}), " estimate"])`. Such a text wraps, turns and sizes its cell as any other. `span`, `TextLayer` and the texts of `t.frame` take such a list too.

`pad` is the space at the left and the right of a text, in em. `pad_left`, `pad_right`, `pad_top` and `pad_bottom` set one side, and a row grows to fit: `t.cells[:, :].set(pad_top=0.4, pad_bottom=0.4)`.

`mtk.table(df, spare_width=...)` says which columns get the width that is left over: the data columns in equal parts ("columns"), the row labels ("labels") or the wrapped texts ("wrapped"). A list is tried in order: `["wrapped", "labels"]` takes the wrapped texts if there are any, else the row labels. With "labels" and "wrapped", `min_col_width` sets a least width of the data columns, in em. This matters most in a figure or axes of a fixed size: one sized by the texts has little width left over.

`bold`, `italic` and `color` are shortcuts for one property of `set` each: `fontweight`, `fontstyle` and `color`. Each takes a value, a mapping of cell values or a function of the cell value. A value that is no key of the mapping leaves the cell unchanged; a mapping works only in these shortcuts, not in `set`. They take `na_action` and `pass_cell` as `set` does. `bold(False)` and `italic(False)` set the text back to normal. `t.rows[["Total"]].bold()`, `t.loc[:, "Status"].color({"Late": "red", "Done": "grey"})`.

```{eval-rst}
.. autofunction:: bold
.. autofunction:: italic
.. autofunction:: color
```

`color("auto")` makes a text white or dark by the fill of its cell: `t.body.heat().color("auto")`.

`align_decimals` lines up the numbers of each column on their decimal marks; stars, percent signs and parentheses do not move the digits.

```{eval-rst}
.. autofunction:: align_decimals
```

## Draw by value

A plain verb returns the selection, so verbs chain: `t.loc[...].shade().outline()`.

`heat`, `data_bars` and `icons` share a colour scale if they get the same `cmap` and `norm`, also in several tables. The layer group of each holds the scale for a colorbar: `fig.colorbar(t.layers["heat"][-1].mappable, ax=ax)`.

```{eval-rst}
.. autofunction:: heat
.. autofunction:: data_bars
.. autofunction:: icons
.. autofunction:: delta_arrows
.. autofunction:: ratings
.. autofunction:: status
.. autofunction:: images
.. autofunction:: two_line
.. autofunction:: highlight_max
.. autofunction:: highlight_min
.. autofunction:: highlight_between
.. autofunction:: highlight_null
```

## Draw a shape

```{eval-rst}
.. autofunction:: shade
.. autofunction:: outline
.. autofunction:: rule
.. autofunction:: span
.. autofunction:: annotate
```

## Add an object

An `add_*` verb returns what it adds, not the selection.

```{eval-rst}
.. autofunction:: add_footnote
.. autofunction:: add_bracket
.. autofunction:: add_badge
.. autofunction:: add_content
.. autofunction:: add_note
```

## Run your own function

`Selection.map` calls a function for each cell, with its value or, with `pass_cell=True`, with the cell itself. `apply` calls a function on each column (`axis=0`), each row (`axis=1`) or the whole selection (`axis=None`), each as a `Selection`; see [Your own function on cells](#own-function).

```{eval-rst}
.. automethod:: Selection.map
.. autofunction:: apply
```

`Selection.iter_cells` yields each selected cell as a selection of one cell, in reading order, for a loop over the cells.

```{eval-rst}
.. automethod:: Selection.iter_cells
```

`inset` gives a selection of a part of each cell, for a verb that should draw at an edge or in a corner.

```{eval-rst}
.. automethod:: Selection.inset
```

## Write around the table

What surrounds the grid: title, subtitle, notes, footnote list and source, reached as `t.frame`.

```{eval-rst}
.. autoclass:: Frame
   :members: set_title, set_subtitle, add_note, set_source, title, subtitle, notes, footnotes, source, table
```

## Headers and row labels

### Header styles

```{eval-rst}
.. autoclass:: HeaderStyle
```

The presets are `HeaderStyle` values; fields that are not named have their default. `dataclasses.replace(mtk.booktabs, bold_levels=[0])` gives a variant.

| Preset | Value | Look |
|---|---|---|
| `plain_header` | `HeaderStyle()` | One rule under the header |
| `booktabs` | `HeaderStyle(top_rule=True, bottom_rule=True, span_rules=True, trim_span_rules=True)` | Rules above and below the table and under the header, and trimmed rules under the spans |
| `boxed` | `HeaderStyle(box_spans=True, vertical_lines="all")` | A box around each header cell |
| `grouped` | `HeaderStyle(vertical_lines="groups")` | One rule under the header, and lines between the top-level groups |

### Header layout

```{eval-rst}
.. autoclass:: HeaderLayout
   :members: from_columns, blanked, nlevels
.. autoclass:: HeaderSpan
.. autofunction:: parse_period
```

### Expanders and break rules

```{eval-rst}
.. autofunction:: expand_periods
.. autofunction:: expand_datetimes
.. autofunction:: expand_intervals
.. autofunction:: expand_split
.. autofunction:: expand_auto
.. autofunction:: breaks_empty_labels
.. autofunction:: breaks_frequency
```

### Row labels

```{eval-rst}
.. autoclass:: RowStyle
.. autoclass:: RowLayout
   :members: from_frame
```

With `label_columns`, `group_props` puts each outer label over all rows of its group: `RowStyle("columns", group_props={"rotation": 90})` turns it.

The presets are `RowStyle` values; fields that are not named have their default.

| Preset | Value | Look |
|---|---|---|
| `indented_rows` | `RowStyle()` | One label column; each level is indented one step more |
| `title_rows` | `RowStyle(mode="titles", title_props={"fontweight": "bold"})` | The first level as a title row above its rows |
| `label_columns` | `RowStyle(mode="columns", indent=0.0)` | One label column per level |

## Tables and charts

### Charts in cells

`t.plot(col, fn, **kwargs)` is `plot_column(t, col, fn, **kwargs)`.

```{eval-rst}
.. autofunction:: add_axes
.. autofunction:: plot_column
.. autofunction:: cell_bar
.. autofunction:: cell_sparkline
.. autofunction:: cell_dot
.. autofunction:: cell_range
.. autofunction:: cell_winloss
.. autofunction:: cell_bullet
.. autofunction:: cell_interval
.. autofunction:: cell_dumbbell
.. autofunction:: cell_hist
.. autofunction:: cell_donut
```

### Alignment

```{eval-rst}
.. autofunction:: align_columns
.. autofunction:: align_rows
.. autofunction:: align_below
.. autofunction:: align_beside
```

### Links to charts

```{eval-rst}
.. autofunction:: add_row_axes
.. autofunction:: add_column_axes
.. autofunction:: add_color_key
.. autofunction:: add_connection
```

## Write your own verb

### Layers

What a verb draws is a layer: matplotlib artists that follow the cells. `Table.layers` holds all layers of a table, `Selection.layers` those on the selection's cells.

```{eval-rst}
.. autoproperty:: Table.layers
.. autoproperty:: Selection.layers
.. autoproperty:: Table.artists
.. autoclass:: Layer
   :members: set, set_label, get_label, update_positions, remove, set_in_layout, get_in_layout, get_required_width, get_required_height
.. autoclass:: PatchLayer
.. autoclass:: PathLayer
.. autoclass:: TextLayer
.. autoclass:: ImageLayer
.. autoclass:: CellContent
.. autoclass:: AxesLayer
.. autoclass:: LinkLayer
.. autoclass:: LayerGroup
   :members: layers, labels, add, set_in_layout, get_in_layout
.. autofunction:: map_cells
.. autofunction:: selection_transform
```

### Verb toolkit

A verb is a function `verb(selection, *args, per=..., **props) -> Selection`. The names below are what the built-in verbs use, so a verb of your own is equal to a built-in one: it splits the selection by `per=` with `Selection.split` (or refuses `per=` with `refuse_per`), places its artists on `selection.transform` in a `Layer`, which adds new artists to the table's axes and joins `Table.layers`, and returns the selection, so it chains.

```{eval-rst}
.. automethod:: Selection.get_table
.. automethod:: Selection.get_axes
.. automethod:: Selection.get_figure
.. autofunction:: refuse_per
```

### Drawing order

The drawing-order bands of a table made by `table`, from the bottom. A verb sets `zorder` from these names, not from a number.

| Name | Value | What draws there |
|---|---|---|
| `FILL_ZORDER` | 0.5 | Cell fills |
| (matplotlib) | 1, 2 | Filled patches, lines and images without a `zorder`: `shade`, `heat`, `PathLayer`, `ImageLayer` (1) |
| `TABLE_ZORDER` | 2.5 | Cell edges and cell texts (one artist) |
| `CONTENT_ZORDER` | 2.51 | Content layers (`Layer.set_in_layout`), which replace the cell text |
| `SPAN_ZORDER` | 2.55 | `span` (its text 0.01 above) |
| `HEADER_RULE_ZORDER` | 2.6 | Rules and boxes of header and row styles |
| `OUTLINE_ZORDER` | 2.7 | Layers that draw only an edge: `outline`, `rule`, an unfilled `PatchLayer` |
| `TEXT_ZORDER` | 3 | Texts of layers (matplotlib's default for a text) |

## The selection engine

`Cells` is the selection engine's set of drawn cells, without matplotlib; a `Selection` is a `Cells` bound to a drawn table. The engine reads a grid through the members of `GridLike`, so another table builder can select cells on its own grid object. `Cells.rects` gives the cells as disjoint rectangles of drawn positions, for a back end that draws or merges cells by rectangle.

```{eval-rst}
.. autoclass:: Cells
   :members: rects, blocks, split, rows, cols, keys, regions, region, one, iter_cells, where
.. autoclass:: GridLike
.. autoclass:: TableSpec
   :members: from_frame, drawn_rows, drawn_cols, shape, n_header, n_label_cols, title_labels, drawn_row, drawn_col, header_row, label_col, title_rows, empty_rows, region, data_key
.. autoclass:: Region
.. autoclass:: Track
```
