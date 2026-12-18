"""
Sizes and panels
================

Row heights and column widths are in em of the table's font size and are laid out
at each draw: ``bbox`` stretches the rows, ``label_width`` and
``set(height=..., width=...)`` fix sizes. A grid of axes holds one table per panel,
coloured on one scale by ``heat`` with a shared ``Normalize``.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import Normalize

import mpltablelayers as mtl

# sphinx_gallery_thumbnail_number = 3

# %%
# Row heights and column widths
# -----------------------------
# The label column fits its texts and the data columns share the rest of the width.
# A label or a cell text with a line break makes its row taller. With ``bbox``, the
# rows stretch to fill the box and keep their ratios.

rain = pd.DataFrame(
    {
        "Jan": [62, 48, 71, 39, 58, 66],
        "Feb": [48, 39, 55, 31, 44, 52],
        "Mar": [55, 41, 60, 36, 50, 57],
        "Apr": [71, 52, 66, 45, 61, 70],
    },
    index=[
        "Hillford",
        "Lakeside\n(new gauge)",
        "Northgate",
        "Saltmarsh",
        "Westbrook",
        "Oakridge",
    ],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=mtl.booktabs, rows=mtl.indented_rows, fontsize=11,
    bbox=(0, 0, 1, 1),
)  # fmt: skip

_ = plt.tight_layout()

# %%
# Fixed sizes
# -----------
# Without ``bbox``, rows keep their height in points when the figure or the axes
# changes size: 1.2 em, or the multiple of that set with ``set(height=...)``.
# ``label_width`` fixes the width of the label column, in em; ``set(width=...)``
# fixes the width of any selected column. The other columns share what is left.

fig, ax = plt.subplots(figsize=(4.2, 2.9))
ax.axis("off")
t = mtl.table(
    rain, ax=ax, header=mtl.booktabs, rows=mtl.indented_rows, fontsize=11,
    loc="center", label_width=10,
)  # fmt: skip
_ = t.cells[:, :].set(height=1.4)
_ = t.loc[:, "Apr"].set(width=4, facecolor="#e3eef8")

_ = plt.tight_layout()

# %%
# Small multiples
# ---------------
# ``mtl.table`` draws in any axes, so a grid of ``plt.subplots`` holds one small
# table per panel. ``heat`` with one shared ``Normalize`` colours every table on the
# same scale, so a colour means the same temperature in each city. ``edges="open"``
# leaves out the outer border. Each table gives the made-up mean temperature of a
# city by season and year.

seasons = ["Win", "Spr", "Sum", "Aut"]
years = ["2024", "2025", "2026"]
cities = {
    "Northport": [[1, 9, 18, 10], [2, 10, 19, 10], [2, 11, 20, 11]],
    "Eastvale": [[4, 12, 22, 13], [5, 13, 24, 13], [5, 13, 23, 14]],
    "Southbay": [[11, 17, 27, 19], [12, 18, 28, 19], [12, 19, 29, 20]],
    "Westmoor": [[-3, 7, 16, 7], [-2, 8, 17, 8], [-1, 8, 18, 9]],
}
norm = Normalize(vmin=-20, vmax=45)  # wide, so the text stays readable

fig, axes = plt.subplots(2, 2, figsize=(6, 4.2))
for ax, (city, temps) in zip(axes.flat, cities.items(), strict=True):
    ax.axis("off")
    frame = pd.DataFrame(temps, index=years, columns=seasons)
    t = mtl.table(
        frame, ax=ax, bbox=(0, 0, 1, 1), fontsize=10, cellLoc="center", edges="open"
    )
    t.loc[:, :].heat("RdBu_r", norm=norm)
    ax.set_title(city, loc="left", fontsize=10, fontweight="bold")

_ = plt.tight_layout()
