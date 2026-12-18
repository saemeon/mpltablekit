"""
Charts on the cell centres
==========================

``add_row_axes`` maps ``x = i`` to the centre of the i-th column, so a line or bars
through ``range(n)`` pass over the cells of each column; ``add_column_axes`` maps
``y = i`` to the i-th row, so each bar sits in its row. ``add_color_key`` draws
swatches in the colours of the lines, and an empty row or column holds a chart.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

# %%
# A trend row and a column of totals
# ----------------------------------
# The made-up sales of three shops fill the table. A row "Trend" without values
# holds the line chart of the three shops, and an empty column (``empty_cols``)
# holds a bar of each shop's total. Swatches before the row labels match the line
# colours.

sales = pd.DataFrame(
    {
        "Jan": [42, 35, 28],
        "Feb": [45, 33, 30],
        "Mar": [51, 36, 29],
        "Apr": [48, 41, 34],
        "May": [56, 44, 33],
        "Jun": [61, 43, 38],
    },
    index=["North", "Centre", "South"],
)
colors = ["#4a7ab5", "#c0504d", "0.45"]
# a row without values for the chart
drawn = pd.concat([sales, pd.DataFrame(index=["Trend"], columns=sales.columns)])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    drawn,
    ax=ax,
    bbox=(0.04, 0, 0.96, 1),
    fontsize=11,
    cellLoc="center",
    edges="open",
    empty_cols=[6],
    formats={col: lambda v: "" if pd.isna(v) else f"{v:.0f}" for col in sales},
)
t.cells[0, 7].span("Total")
t.header[0].rule("below")
t.rows["Trend"].rule("above", linewidth=0.5, color="0.6")
# the chart row is three rows high, the column of totals 6 em wide
_ = t.rows["Trend"].set(height=3)
_ = t.cells[:, 7].set(width=6)

# A line through the months: the axes covers the six month cells of the row
# "Trend"; x = 0 is the centre of "Jan", x = 5 the centre of "Jun".

trend = t.loc["Trend", :].add_row_axes(pad=(0, -6))
for shop, color in zip(sales.index, colors, strict=True):
    trend.plot(range(6), sales.loc[shop], color=color, marker="o", markersize=3)

# Bars in their rows: the axes covers the body rows of the empty column; y = 0
# is the first shop.

totals = t.cells[1:4, 7].add_column_axes(pad=(-6, 0))
bars = totals.barh(range(3), sales.sum(axis=1), height=0.6, color=colors)
totals.set_xlim(0, 380)
for i, value in enumerate(sales.sum(axis=1)):
    totals.text(value + 5, i, f"{value}", va="center", fontsize=10)

# A colour key: one swatch per row label, in the colour of its line.

_ = t.labels[sales.index.tolist()].add_color_key(
    trend.get_lines(), kind="patch", size=7
)

_ = plt.tight_layout()

# %%
# A chart row under the table
# ---------------------------
# An empty row at the end of the data is drawn below the last row, so it can hold a
# chart. The table lists the made-up bike rentals of four stations per month. The
# key ``"_chart"`` has no values and starts with "_", so it is not drawn as a label:
# the row is an empty row. Its bars show the total of each month.

rentals = pd.DataFrame(
    {
        "Jan": [112, 84, 61, 45],
        "Feb": [128, 90, 66, 52],
        "Mar": [176, 131, 98, 70],
        "Apr": [231, 172, 140, 96],
        "May": [289, 214, 181, 127],
        "Jun": [342, 251, 207, 149],
    },
    index=["Harbour", "Station", "Park", "Campus"],
)
# an empty row at the end: no drawn label ("_" ...) and no values
rentals_drawn = rentals.reindex([*rentals.index, "_chart"])

fig, ax_rent = plt.subplots(figsize=(6, 4.2))
ax_rent.axis("off")
t_rent = mtl.table(
    rentals_drawn,
    ax=ax_rent,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    cellLoc="center",
    edges="open",
)
t_rent.header[0].rule("below")
t_rent.rows["Campus"].rule("below", linewidth=0.5, color="0.6")

# The chart row keeps its key: ``t.loc["_chart"]`` selects its month cells,
# without the label column, and ``t.labels["_chart"]`` its label cell.
# ``height=3`` makes it three rows high.

chart_row = t_rent.loc["_chart"]
chart_row.set(height=3)
month_bars = chart_row.add_row_axes(pad=(-4, -6))
month_totals = rentals.sum()
month_bars.bar(range(6), month_totals, width=0.6, color="0.75")
month_bars.set_ylim(0, 1.25 * month_totals.max())
for i, total in enumerate(month_totals):
    month_bars.text(i, total, f"{total}", ha="center", va="bottom", fontsize=9)
_ = t_rent.labels["_chart"].set(text="Total", va="top")

_ = plt.tight_layout()
