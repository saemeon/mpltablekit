"""
Header presets and options
==========================

The presets ``booktabs``, ``plain_header``, ``boxed`` and ``grouped`` draw the same
two-level header in four ways; pass one as ``header=`` to ``mtl.table``. A
``HeaderStyle`` of your own sets spans, vertical lines and rules, and
``Selection.set`` sets the header height, the vertical alignment and the edge width.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = pd.MultiIndex.from_product([["2024", "2025"], ["H1", "H2"]])
sales = pd.DataFrame(
    [
        [412, 465, 438, 501],
        [298, 341, 322, 360],
        [156, 170, 188, 214],
        [87, 95, 102, 99],
        [64, 71, 69, 80],
    ],
    index=["Coffee", "Pastries", "Sandwiches", "Juices", "Gift cards"],
    columns=columns,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    sales,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
_ = plt.tight_layout()

# %%
# All four presets
# ----------------
# ``plain_header`` draws one rule under the header, ``booktabs`` adds top,
# bottom and trimmed span rules, ``boxed`` draws a box around each header cell
# and ``grouped`` a line between the top-level groups.
presets = {
    "plain_header": mtl.plain_header,
    "booktabs": mtl.booktabs,
    "boxed": mtl.boxed,
    "grouped": mtl.grouped,
}
fig, axs = plt.subplots(2, 2, figsize=(9, 6.2))
for ax, (name, style) in zip(axs.flat, presets.items(), strict=True):
    ax.axis("off")
    ax.set_title(name, loc="left", fontsize=11, family="monospace")
    t = mtl.table(
        sales,
        ax=ax,
        header=style,
        rows=mtl.indented_rows,
        bbox=(0, 0, 1, 0.92),
        fontsize=10,
    )

_ = plt.tight_layout()

# %%
# Header height, alignment and lines
# ----------------------------------
# The next table shows the made-up mean rainfall of six cities, in mm per month,
# by quarter. With ``span="blank"`` a year stands above its first quarter only;
# the last column, "Mean", has no quarter.
#
# ``t.header[:].set(height=1.4, va="bottom")`` makes each header row 1.4 times
# the height of a body row and puts its texts a quarter of their font size above
# the bottom edge. ``height`` acts on whole rows, label column included.
# ``vertical_lines="labels"`` draws a line left of each cell with a label only.
#
# ``linewidth`` is the width of the cell edges, in points; ``edgecolor`` their
# colour. ``edges="horizontal"`` draws them between the rows, and the header
# cells of a header style draw none. The header lines are not cell edges:
# ``rule_width`` of the header style sets their width.

rain_columns = [*pd.period_range("2024Q3", periods=4, freq="Q"), "Mean"]
rain = pd.DataFrame(
    [
        [62, 81, 74, 58, 69],
        [35, 48, 52, 30, 41],
        [88, 112, 95, 79, 94],
        [21, 44, 39, 18, 31],
        [54, 70, 66, 47, 59],
        [40, 57, 61, 36, 49],
    ],
    index=["Harbourtown", "Millbrook", "Westfell", "Sandmere", "Oakridge", "Lowfield"],
    columns=rain_columns,
)

style = mtl.HeaderStyle(
    span="blank", vertical_lines="labels", bold_levels=[0], rule_width=1.2
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=style, edges="horizontal", bbox=(0, 0, 1, 1), fontsize=11
)
t.header[:].set(height=1.4, va="bottom")
t.cells[:, :].set(linewidth=0.4, edgecolor="0.6")

_ = plt.tight_layout()

# %%
# Lines left of labels or of spans
# --------------------------------
# ``vertical_lines="all"`` draws a line left of every span, down to the lowest
# level, so a line runs through the empty cell under "Mean". ``"labels"`` draws
# each line in the cell of its label only: none left of a blank repeat of the
# year, and none through the empty cell under "Mean".

fig, axs = plt.subplots(2, 1, figsize=(6, 4.5))
for ax, lines in zip(axs, ["all", "labels"], strict=True):
    ax.axis("off")
    ax.set_title(
        f'vertical_lines="{lines}"', loc="left", fontfamily="monospace", fontsize=10
    )
    style = mtl.HeaderStyle(span="blank", vertical_lines=lines, bold_levels=[0])
    t = mtl.table(rain.head(3), ax=ax, header=style, bbox=(0, 0, 1, 1), fontsize=10)
    t.header[:].set(height=1.4, va="bottom")

_ = plt.tight_layout()
