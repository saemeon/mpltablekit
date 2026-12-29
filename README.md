[![PyPI](https://img.shields.io/pypi/v/mpltablekit)](https://pypi.org/project/mpltablekit/)
[![Python](https://img.shields.io/pypi/pyversions/mpltablekit)](https://pypi.org/project/mpltablekit/)
[![Docs](https://img.shields.io/badge/docs-saemeon.github.io%2Fmpltablekit-blue)](https://saemeon.github.io/mpltablekit/)
[![Tests](https://github.com/saemeon/mpltablekit/actions/workflows/test.yml/badge.svg)](https://github.com/saemeon/mpltablekit/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

# mpltablekit

**Tables for matplotlib, styled the way you select in pandas.**

mpltablekit turns a pandas DataFrame into a finished table in a matplotlib
figure. Select cells with `loc`, `iloc` or a condition, then say what happens to
them: make them bold, colour them by value, draw a bar, add a footnote. Every part
is a matplotlib artist, so a table sits beside your charts and saves as vector
graphics.

![A table with two header levels, two inserted title rows, a bold total, data bars, an outline, a footnote, a title and a source](https://raw.githubusercontent.com/saemeon/mpltablekit/main/docs/assets/showcase.png)

**Full documentation at [saemeon.github.io/mpltablekit](https://saemeon.github.io/mpltablekit/)**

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

## The model

![The model: draw the table, add rows, select cells, say what happens to them, write around the table](https://raw.githubusercontent.com/saemeon/mpltablekit/main/docs/_static/model.svg)

1. **Draw the table.** `mtk.table(df, ax=ax)`. The columns give the header levels;
   `theme="report"` gives rules, number formats and alignment for a report;
   `"minimal"` and `"striped"` give the same with another look.
2. **Add rows, if needed.** `insert_title_row` and `insert_empty_row` go above or
   below a selected row. Do this before any styling.
3. **Which cells?** `t.loc` and `t.iloc` take what pandas takes, `pd.col`
   expressions included. `t.rows`, `t.header` and `t.labels` select parts of the
   table, `sel.where(cond)` narrows a selection, and `|`, `&` and `-` combine two.
4. **What happens to them?** Call a verb on the selection. A plain verb returns
   the selection, so calls chain: `sel.bold().outline()`. An `add_*` verb returns
   what it adds.
5. **Around the table.** `t.frame` writes the title or caption, the
   subtitle, the notes and the source.

## What can happen to cells

| | Verbs |
|---|---|
| Change the cells | `set`, `bold`, `italic`, `color`, `indent` |
| Draw by value | `heat`, `data_bars`, `icons`, `delta_arrows`, `ratings`, `status`, `images`, `two_line`, `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null` |
| Draw a shape | `shade`, `outline`, `rule`, `span`, `annotate` |
| Add an object | `add_footnote`, `add_bracket`, `add_badge`, `add_content`, `add_axes`, `add_connection` |
| Run your own function | `map` on each cell, `apply` on each column or row |

To draw in a part of each cell, take an inset first:
`t.body.inset(4, loc="left").heat()` colours a stripe at the left edge.

Each verb is also a function: `sel.shade()` is `mtk.shade(sel)`. Only `map` is a
method alone.

With `map` and `apply`, your own function uses the same verbs:

```python
def mark_small(cell):
    if cell.value < 60:
        cell.italic().color("0.5")


t.loc["Bread":"Tea", "2026"].map(mark_small, pass_cell=True)
```

## Long texts

`set` has three ways to fit a long text, in any row or column:

```python
t.header[:].set(rotation=90)  # turn it: the row grows
t.labels[:].set(wrap=True)  # break it at the column width: the row grows
t.labels[:].set(max_lines=1)  # cut it, with an ellipsis
```

`mtk.table(sales, spare_width="wrapped")` gives the width that is left over to the
wrapped texts; `spare_width="labels"` gives it to the row labels, and
`spare_width=["wrapped", "labels"]` to the row labels if no text wraps.

## Padding and words of their own look

`set` also gives a text more room on one side, and a look of their own to some of
its words:

```python
t.cells[:, :].set(pad_top=0.4, pad_bottom=0.4)  # in em: the rows grow
t.labels["Tea"].set(text=["Tea ", ("(new)", {"color": "C3"})])
```

## Your own theme

A `Theme` keeps a look for every table. Its `style` function gets the drawn table;
rows can still be inserted afterwards.

```python
def style(t):
    t.header[:].set(facecolor="#4a7ab5", color="white", fontweight="bold")


blue = mtk.Theme(fontsize=11, format_numbers=True, align_by_type=True, style=style)
mtk.register_theme("blue", blue)
t = mtk.table(sales, theme="blue")
```

[mpl-brandpacker](https://github.com/saemeon/mpl-brandpacker) packs such a theme
into a company's own `pyplot`.

## Headers and row labels

- Header styles are presets (`booktabs`, `boxed`, `grouped`) or your own
  `HeaderStyle`. Expanders such as `expand_periods` turn flat period or date
  columns into header levels.
- A row MultiIndex gives title rows, indented labels or one column per level
  (`title_rows`, `indented_rows`, `label_columns`).

## Tables next to charts

- **Charts in cells:** `t.plot(col, fn)` draws a sparkline, a bar or your own
  chart in each cell of a column.
- **Tables lined up with a chart:** `align_below` and `align_beside` put the
  columns or rows on the ticks or bars of an axes; `add_connection` draws a line
  from a cell to a data point.

## Under the hood

A selection knows where its cells are, and gives that as a matplotlib transform:
`sel.transform` maps (0, 0) to the bottom left and (1, 1) to the top right of its
cells, and stays current when the figure changes. So any matplotlib artist can sit
on cells:

```python
from matplotlib.patches import Rectangle

coffee = t.loc["Coffee", "2026"]
ax.add_patch(Rectangle((0, 0), 1, 1, transform=coffee.transform, fill=False, lw=2))
```

The verbs draw this way too. What they draw stays in `t.layers`, e.g.
`t.layers["outline"][-1]`, to change or remove later.

## Works with

- **[blume](https://github.com/swfiua/blume) and
  [plottable](https://github.com/znstrider/plottable) tables:** the same selections
  and verbs, except `span` and content that makes room on a plottable table.

## Documentation

- Docs: [saemeon.github.io/mpltablekit](https://saemeon.github.io/mpltablekit/)
- Gallery: [saemeon.github.io/mpltablekit/auto_examples](https://saemeon.github.io/mpltablekit/auto_examples/index.html)
- For agents: [llms.txt](https://saemeon.github.io/mpltablekit/llms.txt)
- Changes: [CHANGELOG.md](https://github.com/saemeon/mpltablekit/blob/main/CHANGELOG.md)

## Licence

MIT
