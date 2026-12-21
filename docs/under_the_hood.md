# Under the hood

[The model](#the-model) on the start page shows how you use the library. This page shows how mpltablekit is built: five levels, one call traced through them, and a verb of your own. You need it only to write your own verbs or to find out why something is drawn where it is.

## Five levels

![The five levels of mpltablekit, from the selection engine at the bottom to the verbs at the top](_static/under_the_hood/levels.svg)

Each level uses only the level below it.

1. **Selection engine.** `TableSpec` describes the grid: header rows, title rows, empty rows and label columns. `t.loc`, `t.iloc`, `t.cells`, `t.rows`, `t.header` and `t.labels` turn your keys into `Cells`, a set of drawn (row, column) positions. This level uses only pandas and numpy. It never draws. Any object with the `GridLike` interface can use it.
2. **Drawn table.** `mtk.table(df, ...)` draws the cells on the axes with a back end (matplotlib, blume or plottable). It then fits column widths and row heights to the content, and applies the theme and the header and row styles. `t.frame` holds the title, notes and source around the table.
3. **Bridge: `Selection`.** A selection binds `Cells` to a drawn table. `sel.transform` maps the box around the selected cells to (0, 0)–(1, 1), so a layer draws in that box and needs no pixel sizes. `sel.split(per)` cuts a selection into blocks of adjacent cells, into single cells, or keeps it as one box. `sel.values` gives the data, and `sel.layers` gives the layers on these cells.
4. **Base layers.** `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer` and `ImageLayer` each draw matplotlib artists on a selection. `CellContent` packs texts and images in a cell with matplotlib's `offsetbox`. `LayerGroup` holds several layers under one label. Every layer is registered in `t.layers` and is placed again after each layout, so it stays on its cells when the figure changes size.
5. **Verbs.** `shade`, `outline`, `heat`, `data_bars`, `ratings` and the other verbs act on a selection. A plain verb returns the selection, so calls chain. An `add_*` verb returns what it adds, for example the new axes.

`set` is the one verb that does not draw a layer. It changes the drawn table's own cells (text, colour, alignment, size). Its shortcuts `bold`, `italic` and `color` do the same.

## One call, traced

![The call t.loc["Bread", "Q2"].shade().outline() passing through the five levels](_static/under_the_hood/one_call.svg)

```python
t.loc["Bread", "Q2"].shade().outline()
```

1. `t.loc["Bread", "Q2"]` asks the engine for the drawn position of the row key `"Bread"` and the column key `"Q2"`. On a table with one header row, that is cell (3, 2) if `"Bread"` is the third data row. The result is a `Selection` on these `Cells`.
2. `shade()` makes a `PatchLayer` on the selection: a rectangle from (0, 0) to (1, 1) in `sel.transform`. It returns the selection.
3. `outline()` makes a second `PatchLayer` on the same selection, with no fill. It also returns the selection.
4. At each draw, the table runs its layout (widths, heights, frame), and then every layer in `t.layers` moves to the new position of its cells.

## Drawing order

```{image} _static/under_the_hood/zorder.svg
:alt: The z-order bands of mpltablekit
:width: 80%
```

Layers draw in fixed bands, so a fill stays below the cell text and an outline stays above the cell edges. The bands are public: `FILL_ZORDER` (0.5), `TABLE_ZORDER` (2.5), `CONTENT_ZORDER` (2.51), `SPAN_ZORDER` (2.55), `HEADER_RULE_ZORDER` (2.6), `OUTLINE_ZORDER` (2.7) and `TEXT_ZORDER` (3). Give a layer `zorder=` to put it in another band.

## Finding a layer again

```{image} _static/under_the_hood/registry.svg
:alt: The layer registry, t.layers, by label
:width: 80%
```

`t.layers[label]` holds one entry for each call of that verb, in order, so `t.layers["shade"][-1]` is the last shade. A verb that draws several parts gives a `LayerGroup`, whose parts are found by their own labels. `sel.layers` gives the layers that overlap a selection. Each layer has `.remove()`.

(own-function)=
## Your own function on cells

Most changes need no verb of your own. A function on a selection is enough:

| You want to | Use | Your function gets |
|---|---|---|
| style the cells that meet a condition | `sel.where(cond).set(...)` | the data, as a DataFrame |
| turn each value into content | `sel.map(func)` | the value; it returns a box or None |
| do anything to each cell | `sel.map(func, pass_cell=True)` | the cell |
| do anything to each column or row | `sel.apply(func, axis=0)` or `axis=1` | the column or row |

A cell, a column and a row are selections too, so your function uses the same verbs on them as you use on the whole table:

```python
from matplotlib.offsetbox import TextArea


def mark(cell):
    if cell.value < 0:
        cell.set(color="C3").outline(edgecolor="C3")
    if cell.value > 40:
        cell.add_content(TextArea("> 40"))


t.loc[:, "Change"].map(mark, pass_cell=True)

# a scale of its own for each column
t.loc[:, ["Sales", "Margin"]].apply(mtk.data_bars, axis=0)
```

`map` with values works as pandas' `Series.map`. `apply` takes `axis` as pandas' `Styler.apply` does, but it passes a selection, not a Series: the data is in `part.values`. Both return the selection, so they chain. A plain loop over `sel.iter_cells()` does the same as `map` with `pass_cell=True`.

`map`, `map_cells` and `set` also call your function on missing values, as pandas does, so you can mark them. Pass `na_action="ignore"` to skip them.

## A verb of your own

A verb is a function that takes a selection. This one draws an ellipse around each selected cell:

```python
from matplotlib.patches import Ellipse

import mpltablekit as mtk


def circle(sel, *, per="cell", **props):
    layers = [
        mtk.PatchLayer(part, Ellipse((0.5, 0.5), 1.1, 1.3), fill=False, **props)
        for part in sel.split(per)
    ]
    mtk.LayerGroup(sel, layers, label="circle")
    return sel


circle(t.body.where(lambda d: d > 40), edgecolor="C3", linewidth=1.5)
```

- The ellipse is given in the cell's box, (0, 0)–(1, 1), so it fits any cell size and follows the cell when the figure changes size.
- `sel.split(per)` gives one part for each cell; `per="block"` would draw one ellipse around each block of adjacent cells.
- `LayerGroup(..., label="circle")` registers the parts, so `t.layers["circle"][-1]` finds them and `.remove()` removes them in one step.
- The function returns the selection, as the plain verbs do, so it chains with them.

`mtk.Selection.circle = circle` makes it a method: `t.loc["Bread", :].circle(edgecolor="C3")`.

### Build on another verb

A verb can call other verbs. The layer that a verb just made is the last one under its label, so take it from there to change it or to group it:

```python
def flag(sel, text, **props):
    sel.shade(facecolor="#fbe3b8").outline("round", **props)
    outline = sel.layers["outline"][-1]
    outline.set(linestyle="--")
    sel.add_badge(text)
    return sel


flag(t.loc["Bread", ["Q2"]], "check", edgecolor="C1")
```

The gallery example [A verb of your own](auto_examples/own/plot_0_own_verb.rst) builds this verb further: a property that is a function of the values, and a drawing-order band.
