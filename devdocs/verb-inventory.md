# Inventory of the operations (2026-12-19)

Question (owner, 2026-12-19): would one generic per-part operation, with `Selection.map` as its public face, make the core simpler, with most verbs built on top of it?

Read from the code on main at 97456a9: every public function whose first parameter is a selection or a table, plus the `Selection` methods without a function.

## Columns

- **Parts**: how the operation cuts the selection. *cell*: one part per cell. *per=*: the user chooses cells, blocks or the whole box. *whole*: one part, the whole selection. *row*: one change per data row.
- **Draws with**: the level below that the operation uses.
- **Needs all values first**: a scale, a threshold or a maximum that is computed over the selection before any part is drawn.
- **Plumbing today**: how the operation loops and registers its layers.
- **On a shared primitive**: whether it fits "cut into parts, make something per part, register as one labelled group, return the selection".

## Cell look: the drawn cells themselves

| Operation | Parts | Draws with | Needs all values first | Plumbing today | On a shared primitive |
|---|---|---|---|---|---|
| `Selection.set` | cell | drawn cells (no layer) | no; a property may be a function of the value | one batch call over the selection | no: it is the cell-style base itself, and it is fast because it is a batch |
| `bold`, `italic`, `color` | cell | `set` | no | one line each | already thin |
| `ratings` | cell | `set(text=)` per cell | the scale | own loop over cells | yes, as a function that returns a dict of cell properties |
| `status` | cell | `set` per cell | the mapping | own loop over cells | yes, as above |

## Content in a cell: `CellContent`

| Operation | Parts | Draws with | Needs all values first | Plumbing today | On a shared primitive |
|---|---|---|---|---|---|
| `Selection.map` | cell | `CellContent` | no | own loop, `LayerGroup` | it is the public face of the per-cell case |
| `icons(in_layout=True)`, `delta_arrows(in_layout=True)` | cell | `CellContent` (mark plus a copy of the text) | thresholds (`icons`) or the sign | `_icon_layers` loop, `LayerGroup` | yes: a function that returns a box |

## Decoration per cell: one layer per cell, the text stays

| Operation | Parts | Draws with | Needs all values first | Plumbing today | On a shared primitive |
|---|---|---|---|---|---|
| `heat` | cell | `PatchLayer` | the colour scale (all, per row or per column) | own loop, `LayerGroup` | yes, after the scale |
| `data_bars` | cell | `PatchLayer`, `PathLayer` | the bar scale | own loop, `LayerGroup` | yes, after the scale |
| `icons`, `delta_arrows` (default) | cell | `TextLayer` at the cell edge | thresholds or the sign | `_icon_layers` loop, `LayerGroup` | yes |
| `images` | cell | `ImageLayer` | no (a lookup by value) | own loop, `LayerGroup` | yes |
| `highlight_max`, `highlight_min`, `highlight_null`, `highlight_between` | cell | `where`, then `PatchLayer` | the maximum, minimum or condition per axis | `highlight._shade` loop, `LayerGroup` | yes, after the condition; close to `where(...).shade(per="cell")` |
| `add_color_key` | cell | marker artists matched to a chart | the chart's artists | own loop, `LayerGroup` | yes |
| `add_footnote` | cell, plus one list | `TextLayer` mark per cell, plus a list in `t.frame` | the numbering over all calls | own loop and the frame | marks yes; the list no |
| `map_cells` | cell | any layer | no | own loop, `LayerGroup` | it is the general per-cell form already |

## Shapes on parts: `per=`

| Operation | Parts | Draws with | Needs all values first | Plumbing today | On a shared primitive |
|---|---|---|---|---|---|
| `shade` | per= | `PatchLayer` | no | `_parts` and `_label` | **already on it** |
| `outline` | per= | `PatchLayer` | no | `_parts` and `_label` | **already on it** |
| `rule` | per= | `PathLayer` | no | `_parts` and `_label` | **already on it** |
| `annotate` | per= | `LinkLayer` | no | `_parts` and `_label` | **already on it** |
| `add_badge` | per= | `TextLayer` | no | `split` and its own `LayerGroup` | yes: the same as `shade` |
| `span` | whole | `PatchLayer`, `TextLayer`, `set` | no | own code | one part; no gain |
| `add_bracket` | whole | bracket artists, `set` | no | own code | one part; no gain |

## Axes and links

| Operation | Parts | Draws with | Needs all values first | Plumbing today | On a shared primitive |
|---|---|---|---|---|---|
| `add_axes`, `add_row_axes`, `add_column_axes` | whole | `AxesLayer` | no | one call | returns the axes (`add_*`); no gain |
| `add_connection` | whole | `LinkLayer` | no | one call | no gain |
| `Table.plot_column` | cell of one column | `add_axes` per cell | no (a function per cell) | own loop | yes: a function of the cell that adds axes |

## Structure, layout and frame: not about cells

| Operation | What it changes | On a shared primitive |
|---|---|---|
| `indent`, `insert_title_row`, `insert_empty_row` | the row layout of the grid | no |
| `align_below`, `align_beside`, `align_columns`, `align_rows` | sizes from another axes | no |
| `Table.add_note`, `t.frame` | texts around the table | no |

## Findings

1. **The primitive exists already, privately.** `layers._parts(selection, per)` cuts the selection, and `layers._label(selection, layers, label)` labels one layer or groups several. Four verbs use them: `shade`, `outline`, `rule`, `annotate`.
2. **About 14 per-cell operations write their own loop** over the cells and make their own `LayerGroup`: `heat`, `data_bars`, `images`, `icons`, `delta_arrows`, the four `highlight_*`, `add_color_key`, `map_cells`, `map`, `ratings`, `status`, `plot_column`. `add_badge` repeats the `per=` loop of `shade`. The loops are 5 to 10 lines each, so a shared primitive removes roughly 80 to 120 lines. The larger gain is consistency: one place for skipping missing values, labels in `Table.layers`, and the return value.
3. **Many per-cell operations need all values first.** `heat`, `data_bars`, `highlight_*` and `icons` compute a scale, threshold or maximum over the selection, then draw per cell. On a primitive they become "compute, then a function per part that uses the result". `map` alone cannot hide this step, and need not.
4. **Not every operation is per part.** `set` and its shortcuts are a batch on the drawn cells, and the speed matters. Rebuilding them as one layer per cell costs about 0.13 s per 1000 cells (`design-content-layers.md`). Structure, alignment and the frame are not about cells. One-part operations (`span`, `add_bracket`, `add_axes`, `add_connection`) gain nothing.
5. **So the shape is three bases, not one:** the drawn cells (`set`, batch), the per-part primitive (most verbs), and the grid (structure and layout). `map` is the public face of the per-part primitive, per cell.

## Options

| Option | What | Effort | Risk |
|---|---|---|---|
| A. Leave it | Verbs keep their own loops. | none | Loops drift apart (missing values, labels). |
| B. Private consolidation | One private `_apply(selection, per, make, label)` built from `_parts` and `_label`; the per-cell verbs and `add_badge` move onto it. No API change. | about 1 day | Low: every figure must stay pixel-equal and all tests green; the verb pattern (load-bearing) is unchanged. |
| C. B plus a wider `map` | `map(func, per="cell")` accepts an offsetbox, a dict of cell properties, a function of the part, or None; `per=` makes it the public face of the primitive. `map_cells` stays as the long form, or is deprecated later. | B plus about 1 hour | Low to medium: one public method grows; `map` then explains `map_cells` away, which is a separate decision. |

Recommendation: C, done as B first (no API change, checked by pixel-equal figures), then the wider `map` on top of it.

## Outcome (2026-12-21)

Neither B nor C as written. The private-name rule for verb modules (`tests/test_verb_imports.py`) rules out one shared private primitive, so the loops of `heat`, `map_cells`, `map` (in `layers.py`) and of `data_bars`, `icons`, `delta_arrows`, `images` (in `cellmarks.py`) share one helper per module, `_valued_cells`. The public side became `map(pass_cell=True)`, `apply` and `add_content`; see the log.
