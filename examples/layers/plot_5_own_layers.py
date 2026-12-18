"""
Base layers and layers of your own
==================================

``TextLayer`` writes at a point of a selection, ``AxesLayer`` covers a selection
with a plain axes and ``LinkLayer`` connects a cell to a point in another axes.
``map_cells`` calls a layer once per cell, e.g. ``PatchLayer`` or a function of
your own around any matplotlib artist.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Polygon

import mpltablelayers as mtl

league = pd.DataFrame(
    {"Won": [9, 7, 6, 4], "Lost": [2, 4, 5, 7], "Points": [27, 21, 18, 12], "Form": ""},
    index=["Lions", "Hawks", "Otters", "Bears"],
)
form = {
    "Lions": [3, 3, 1, 3, 3],
    "Hawks": [0, 3, 3, 1, 3],
    "Otters": [3, 0, 1, 3, 0],
    "Bears": [0, 0, 3, 0, 1],
}

fig, (ax, chart) = plt.subplots(1, 2, figsize=(6, 4.2), width_ratios=(3, 2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0.05, 1, 0.9), fontsize=10)

# A small mark in the corner of a cell, as a footnote mark.
mtl.TextLayer(
    t.loc["Otters", "Points"],
    "a",
    (1, 1),
    offset=(-3, -3),
    ha="right",
    va="top",
    fontsize=8,
    color="#c0504d",
)

# One axes per row in the "Form" column: points of the last five games.
for team, points in form.items():
    layer = mtl.AxesLayer(t.loc[team, "Form"], pad=(-6, -5))
    layer.ax.plot(points, marker="o", ms=3, color="#4a7ab5")
    layer.ax.set_ylim(-0.5, 3.5)
    layer.ax.axis("off")

# The chart, and a connector from a cell to its bar.
chart.barh(league.index, league["Points"], color="0.75")
chart.invert_yaxis()
chart.spines[["top", "right"]].set_visible(False)
chart.set_title("Points", fontsize=11)
_ = mtl.LinkLayer(
    t.loc["Lions", "Points"],
    (1, 0.5),
    to=(league.loc["Lions", "Points"], 0),
    to_coords=chart.transData,
    arrowstyle="->",
    color="#c0504d",
)

_ = plt.tight_layout()

# %%
# One patch per cell
# ------------------
# ``map_cells`` calls ``PatchLayer`` once per cell and passes the cell's value
# to each parameter that is a function. Here the ``facecolor`` comes from a
# colormap: this is how ``heat`` colours the cells.

weather = pd.DataFrame(
    {
        "Jan": [-1.2, 3.4, 8.1, -6.5, 12.0],
        "Apr": [9.8, 11.2, 14.6, 4.1, 17.3],
        "Jul": [19.5, 18.0, 24.9, 16.2, 26.4],
        "Oct": [10.1, 12.7, 17.2, 3.9, 20.8],
    },
    index=["Northvale", "Bayside", "Sunford", "Highmoor", "Southport"],
)
norm = TwoSlopeNorm(0, vmin=-10, vmax=30)
cmap = plt.get_cmap("RdBu_r")

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
heat_table = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
mtl.map_cells(mtl.PatchLayer, heat_table.loc[:, :], facecolor=lambda v: cmap(norm(v)))

_ = plt.tight_layout()

# %%
# A layer of your own from a plain artist
# ---------------------------------------
# Any matplotlib artist placed with ``selection.transform`` rides on the cells.
# Here a ``Polygon`` marks the top-right corner of a reading out of range, as a
# spreadsheet marks a comment. ``map_cells`` places the mark on each cell, with
# a colour from the cell's value.

rng = np.random.default_rng(7)
readings = pd.DataFrame(
    rng.normal(7.0, 0.4, size=(6, 4)).round(1),
    index=[f"Sample {i}" for i in range(1, 7)],
    columns=["pH run 1", "pH run 2", "pH run 3", "pH run 4"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
lab = mtl.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

# Plain matplotlib: one triangle in the top-right corner of one cell.
cell = lab.loc["Sample 1", "pH run 1"]
ax.add_patch(
    Polygon([(0.85, 1), (1, 1), (1, 0.7)], transform=cell.transform, color="0.5")
)


# The same as a layer, placed on every cell by map_cells.
def corner_mark(selection, color):
    mark = Polygon([(0.85, 1), (1, 1), (1, 0.7)], color=color)
    return mtl.PatchLayer(selection, mark)


def out_of_range(value):
    return "#c0504d" if abs(value - 7.0) > 0.5 else "none"


mtl.map_cells(corner_mark, lab.loc[:, :], color=out_of_range)

_ = plt.tight_layout()
