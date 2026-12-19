# What is supported

mpltablelayers is heading for its first release, 0.1. This page lists each feature with its status. It follows the project roadmap of 2026-12-18.

| Status | Meaning |
|---|---|
| **Available** | Drawn by today's code. The link goes to its example. |
| **Later** | After 0.1. |

## Available

| Feature | Functions | Example |
|---|---|---|
| A table object from a DataFrame | `table`, `Table` | [A table from a DataFrame](auto_examples/tables/plot_0_first_table.rst) |
| Cells selected by pandas keys (labels, tuples, slices, masks) and by drawn position, also with inserted rows and columns | `.loc`, `.iloc`, `.cells`, `Selection`, `empty_cols` | [Selectors and keys](auto_examples/selections/plot_0_selectors_and_keys.rst) |
| Cells selected by condition, as pandas: functions of the data, `pd.col` expressions, `where`; layers draw one shape per block, cell, box or region | `.loc`, `.rows`, `.header`, `Selection.where`, `per=` | [Conditions and levels](auto_examples/selections/plot_2_conditions_and_levels.rst) |
| Each selection as a matplotlib transform: any artist, `annotate` or `ConnectionPatch` on cells | `Selection.transform` | [Selectors and keys](auto_examples/selections/plot_0_selectors_and_keys.rst) |
| Header styles: presets and your own | `HeaderStyle`, `plain_header`, `booktabs`, `boxed`, `grouped` | [Header presets and options](auto_examples/headers/plot_0_presets_and_options.rst) |
| Row styles: indent in em, title rows, one column per level | `RowStyle`, `indented_rows`, `title_rows`, `label_columns` | [Row styles](auto_examples/rows/plot_0_row_styles.rst) |
| Import from a pandas Styler: fills, bold, italic, colours, alignment, formats, hidden rows ([what it reads](styler.md)) | `table(styler)`, `read_styler` | [Draw a Styler](auto_examples/styler/plot_0_draw_styler.rst) |
| Charts in cells: an axes over a cell or a span; sparklines, bars with a shared scale | `add_axes`, `plot_column`, `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range` | [Sparklines, bars and ranges](auto_examples/charts_in_cells/plot_0_sparklines_and_bars.rst) |
| A frame around the grid: title, notes, footnote list, source, wrapped at the table width | `Table.frame`, `Frame` | [Financial summary](auto_examples/design/plot_0_financial_summary.rst) |
| Layers on a selection: shade, span, outlines (box, round, ellipse, circle), rules, heat colouring, notes, annotations | `shade`, `span`, `outline`, `rule`, `heat`, `add_note`, `annotate` | [Shade, span, outlines, rules and notes](auto_examples/layers/plot_0_basics.rst), [Heat and highlights](auto_examples/layers/plot_1_heat_and_highlights.rst), [Calendars](auto_examples/creative/plot_calendars.rst) |
| Content that makes room: a text, an image or a packed box (value over change, icon or image beside text) replaces the cell text and sizes its row and column | `Layer.set_in_layout`, `in_layout=`, `CellContent`, `images` | [Images and layers that make room](auto_examples/layers/plot_4_images_and_content.rst) |
| Base layers and own layers, one per cell with `map_cells` | `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, `map_cells`, `selection_transform` | [Base layers and layers of your own](auto_examples/layers/plot_5_own_layers.rst) |
| Display text per column, whole rows, the artists a table added | `formats=`, `Table.rows`, `Table.artists` | [Formats, themes and the added artists](auto_examples/tables/plot_1_formats.rst) |
| Mathtext in cells (`$...$`) | matplotlib text | [Formats, themes and the added artists](auto_examples/tables/plot_1_formats.rst) |
| Colours per header group: a span with its own fill over each top-level group | `Table.header`, `span` | [Coloured header groups](auto_examples/headers/plot_2_coloured_groups.rst) |
| blume tables, with styles and every layer | `table(..., backend="blume")` | [Other back ends](auto_examples/integrations/plot_0_back_ends.rst) |
| plottable tables: selections and every layer but `span` | `Table.wrap` | [Other back ends](auto_examples/integrations/plot_0_back_ends.rst) |
| Table aligned to an axes, another table or the figure: column edges below an x axis (dates too), rows beside horizontal bars | `align_columns`, `align_rows`, `align_below`, `align_beside` | [Tables aligned to charts](auto_examples/alignment/plot_0_tables_aligned_to_charts.rst) |

## Header and row layouts

| Feature | Functions | Example |
|---|---|---|
| Header levels from `Period` columns (the year above) | `HeaderLayout.from_columns`, `expand_periods` | [Header levels from column types](auto_examples/headers/plot_1_column_types.rst) |
| Break rules for header spans | `breaks_frequency`, `breaks_empty_labels` | [Header levels from column types](auto_examples/headers/plot_1_column_types.rst) |
| Header levels from timestamp, interval and text columns | `expand_datetimes`, `expand_intervals`, `expand_split`, `expand_auto` | [Header levels from column types](auto_examples/headers/plot_1_column_types.rst) |
| Row labels from a row MultiIndex: indent, parents, titles, empty rows, `"_"` markers | `RowLayout.from_frame` | [Row labels](auto_examples/rows/plot_1_row_layout.rst) |

## Later

| Feature | Notes |
|---|---|
| Data bars | a bar inside each cell, length by value |
| Icon sets and delta arrows | classes by thresholds, ▲ / ▼ by sign |
| Row line and column bars | an axes over a row or column, mapped to the cell centres |
| Footnote marks | marks after the cell text, notes listed below the table |
| Brackets and braces | on one side of a selection, with a label |
| Colour key and connectors to a chart | swatches in label cells, lines from a cell to a chart |
| Badges | small boxed text next to a cell |
| Callouts, margin axes, focus, gradients, stripes, images | after 0.2 |
