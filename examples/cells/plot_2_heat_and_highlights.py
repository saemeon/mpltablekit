"""
Heat colouring and highlights
=============================

``heat`` fills each cell by its value through a colormap; ``colorbar=`` draws
the colour bar of its scale. ``highlight_max``, ``highlight_min``,
``highlight_between`` and ``highlight_null`` shade only the cells whose value
meets a condition.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import TwoSlopeNorm

import mpltablekit as mtk

weather = pd.DataFrame(
    {
        "Jan": [-1.2, 3.4, 8.1, -6.5, 12.0],
        "Apr": [9.8, 11.2, 14.6, 4.1, 17.3],
        "Jul": [19.5, 18.0, 24.9, 16.2, 26.4],
        "Oct": [10.1, 12.7, 17.2, 3.9, 20.8],
    },
    index=["Northvale", "Bayside", "Sunford", "Highmoor", "Southport"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
t.body.heat(
    cmap="RdBu_r",
    norm=TwoSlopeNorm(0, vmin=-10, vmax=30),
    colorbar={"label": "Mean temperature (°C)", "shrink": 0.9},
)
# white or black text, whichever reads better on the fill
t.body.color("auto")

_ = plt.tight_layout()

# %%
# Highlight the largest, the smallest and the missing values
# ----------------------------------------------------------
# The highlight methods work as the methods of the same name of pandas'
# ``Styler``. ``axis=0`` compares within each column, ``axis=1`` within each
# row and ``axis=None`` over the whole selection; all cells that tie are
# shaded. Each is one patch layer per cell.

readings = pd.DataFrame(
    {
        "Jan": [3.1, -1.4, 8.2, 11.5, 0.6],
        "Apr": [11.8, 9.6, 15.4, 15.4, 10.2],
        "Jul": [22.4, 20.9, 24.7, 22.4, None],
        "Oct": [12.6, 9.8, 17.3, 18.0, 10.9],
    },
    index=["Eastwick", "Fellside", "Redcliff", "Westmere", "Coldharbour"],
)
digits = dict.fromkeys(readings.columns, mtk.fmt_number(1))

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
hl = mtk.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, formats=digits)
hl.body.highlight_max(axis=0, facecolor="#f6d6d5")
hl.body.highlight_min(axis=0, facecolor="#e3eef8")
# a negative pad draws the dashed line inside the cell, apart from its border
hl.body.highlight_null(
    edgecolor="0.4", fill=False, linewidth=1.5, linestyle="--", pad=-3
)

_ = plt.tight_layout()

# %%
# Per row, and a range
# --------------------
# Above, Redcliff and Westmere tie for the warmest April, so both cells are
# shaded. Here ``axis=1`` finds the warmest month of each place.
# ``highlight_between`` with ``left`` and ``right`` marks a range; keyword
# arguments go to the patch, so ``edgecolor`` and ``fill=False`` draw an outline
# instead of a fill.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
rows_hl = mtk.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, formats=digits)
rows_hl.body.highlight_max(axis=1, facecolor="#f6d6d5")
rows_hl.body.highlight_between(
    left=10, right=15, edgecolor="#4a7ab5", fill=False, linewidth=1.5
)

_ = plt.tight_layout()
