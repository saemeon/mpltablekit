"""
Shade, span, outlines, rules and notes
======================================

Each method of a selection puts one layer on its cells: ``shade`` fills them,
``span`` draws one cell over them, ``outline`` outlines them, ``rule`` draws a
line along one edge and ``annotate`` points at them. ``t.frame`` writes a title,
notes and a source around the table. ``per="cell"`` draws one shape per cell
instead of one over the whole selection.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablekit as mtk

sales = pd.DataFrame(
    {
        "Q1": [120, 85, None, 210, 415],
        "Q2": [135, 92, None, 198, 425],
        "Q3": [128, 110, 71, 225, 534],
        "Q4": [160, 131, 90, 260, 641],
    },
    index=["Bread", "Cheese", "Coffee", "Fruit", "Total"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    sales, ax=ax, theme="report", na_rep="", bbox=(0, 0, 0.86, 1), fontsize=11
)

# A shade on one column, header included: above the cell fills, below the texts.
t.cells[:, 4].shade(facecolor="#e3eef8")

# One cell over the two empty cells of a product that started in Q3.
t.loc["Coffee", "Q1":"Q2"].span("new in Q3", style="italic", color="0.4")

# The shapes sit in the middle of their cells, and so do the numbers.
(t.header[0, :] | t.body).set(ha="center")

# Outlines: a box, a rounded box, a circle that stays in its cell and an ellipse.
t.loc["Bread":"Cheese", "Q2"].outline("box", pad=2, edgecolor="#4a7ab5")
t.loc["Fruit", "Q1":"Q2"].outline("round", pad=1, edgecolor="0.5")
t.loc["Cheese", "Q4"].outline("circle", inside=True, pad=-3, edgecolor="0.5", lw=1.5)
t.loc["Fruit", "Q4"].outline("ellipse", pad=3, edgecolor="#c0504d", lw=1.5)

# A rule above the total, trimmed at its ends, and the total in bold.
t.loc["Total", :].rule("above", trim=4)
t.rows[["Total"]].bold()

# A callout with matplotlib's annotate signature.
t.loc["Fruit", "Q4"].annotate(
    "record",
    xy=(1, 0.5),
    xytext=(16, 0),
    textcoords="offset points",
    va="center",
    color="#c0504d",
    arrowprops={"arrowstyle": "->", "color": "#c0504d"},
)

t.frame.set_title("Units sold per quarter")
t.frame.add_note("Record: the best quarter of a product so far.")
t.frame.set_source("Source: made-up shop.")

_ = plt.tight_layout()

# %%
# One shape per cell across title rows
# ------------------------------------
# A selection's ``transform`` is the box around all its cells. A column picked
# with ``iloc`` skips the title rows, but title and empty rows do not split a
# block of cells, so one ``shade`` over it also covers them (left).
# ``per="cell"`` draws one shape per drawn cell, so the title rows stay clear
# (right); ``map_cells`` does the same for any layer.

genres = pd.MultiIndex.from_tuples(
    [
        ("Fiction", "Novels"),
        ("Fiction", "Comics"),
        ("Fiction", "Poetry"),
        ("Non-fiction", "History"),
        ("Non-fiction", "Science"),
        ("Non-fiction", "Travel"),
    ]
)
loans = pd.DataFrame(
    {"March": [412, 158, 37, 96, 121, 64], "April": [398, 171, 45, 88, 134, 79]},
    index=genres,
)

fig, (left, right) = plt.subplots(1, 2, figsize=(7, 4.8))
for panel, title in (
    (left, "column.shade()"),
    (right, 'column.shade(per="cell")'),
):
    panel.axis("off")
    panel.set_title(title, fontsize=10, family="monospace")
    loans_table = mtk.table(loans, ax=panel, bbox=(0, 0, 1, 1), fontsize=10)
    column = loans_table.iloc[:, 1]  # April: body rows only, title rows between
    if panel is left:
        column.shade(facecolor="#e3eef8")
    else:
        column.shade(facecolor="#e3eef8", per="cell")

_ = plt.tight_layout()
