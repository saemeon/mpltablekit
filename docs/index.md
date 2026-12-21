# mpltablekit

**Tables for matplotlib, styled the way you select in pandas.**

mpltablekit turns a pandas DataFrame into a finished table in a matplotlib
figure. Select cells with `loc`, `iloc` or a condition, then say what happens to
them: make them bold, colour them by value, draw a bar, add a footnote. Every part
is a matplotlib artist, so a table sits beside your charts and saves as vector
graphics.

![A table with two header levels, two inserted title rows, a bold total, data bars, an outline, a footnote, a title and a source](assets/showcase.png)

## Installation

```bash
pip install mpltablekit
```

## Example

The code of the table above:

```python
import matplotlib.pyplot as plt
import pandas as pd

import mpltablekit as mtk

# Sales of a made-up café, in thousands
sales = pd.DataFrame(
    {
        ("2025", "H1"): [180, 65, 130, 48, 423],
        ("2025", "H2"): [191, 68, 151, 45, 455],
        ("2026", "H1"): [196, 62, 159, 52, 469],
        ("2026", "H2"): [207, 65, 182, 41, 495],
        ("Growth", "%"): [8.4, -4.4, 20.5, -8.9, 8.8],
    },
    index=["Bread", "Cake", "Coffee", "Tea", "Total"],
)

fig, ax = plt.subplots(figsize=(6, 3.4))
ax.axis("off")

# 1 Draw the table
t = mtk.table(sales, ax=ax, theme="report", bbox=(0, 0, 1, 1), fontsize=11)

# 2 Add rows
t.rows["Bread"].insert_title_row("Bakery")
t.rows["Coffee"].insert_title_row("Drinks")

# 3 Select cells, and 4 say what happens to them
t.rows[["Bread", "Cake", "Coffee", "Tea"]].indent()
t.rows["Total"].bold().rule("above")
t.loc["Bread":"Tea", ("Growth", "%")].data_bars()
t.loc["Coffee", ("2026", "H2")].outline("ellipse", edgecolor="C3")
t.loc["Tea", ("2026", "H2")].add_footnote("Closed for six weeks.")

# 5 Write around the table
t.frame.set_title("Coffee drives the growth")
t.frame.set_source("Source: made-up data, in thousands.")

plt.show()
```

(the-model)=
## The model

You draw a table, select cells, and say what happens to them.

![The model: draw the table, add rows, select cells, say what happens to them, write around the table](_static/model.svg)

1. **Draw the table.** `mtk.table(df)` draws the DataFrame. `header=`, `rows=` and `theme=` give its style.
2. **Add rows, if needed.** `insert_title_row` and `insert_empty_row` go above or below a selected row. The table draws its grid again, so do this before any styling.
3. **Which cells?** Select them as in pandas. The result is a `Selection`.
4. **What happens to them?** Call a verb on the selection. A plain verb returns the selection, so calls chain. An `add_*` verb returns what it adds, for example the new axes. For anything else, `map` and `apply` run [your own function](#own-function) on each cell, column or row.
5. **Around the table.** `t.frame` writes the title, the notes and the source.

## Selections

`t.loc` and `t.iloc` take what pandas' `.loc` and `.iloc` take: labels, positions, slices, lists, boolean masks and functions of the data; `t.loc` also takes `pd.col` expressions, on data columns and row-index levels in the row position and on column levels in the column position. Selections combine with `|`, `&` and `-`. `t.cells` selects drawn cells, header rows included; `t.rows`, `t.header` and `t.labels` select whole rows, header cells and row labels. `Selection.where` narrows a selection by a condition, as pandas' `where`. On any selection, `set` changes the look of the cells, and the layers draw on them: `shade`, `outline`, `rule`, `heat`, `data_bars`, `add_footnote` and more.

## Where next

- The [gallery](auto_examples/index.rst) shows each step as code to copy.
- [Under the hood](under_the_hood.md) explains how a verb draws, and how to write your own.
- The [API reference](api.md) lists every name, grouped by the same steps.
- [Import a pandas Styler](styler.md) draws a table that you have already styled in pandas.

```{toctree}
:hidden:

Gallery <auto_examples/index>
under_the_hood
styler
api
```
