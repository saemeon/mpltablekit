"""
Title rows
==========

``t.titles`` selects the title rows, so ``Selection.set`` gives them a height, an
alignment and a padding. A ``RowStyle`` does the same with ``title_props``. The
title rows come from the first level of a row MultiIndex, or on a plain index
from ``insert_title_row`` (last section).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Fruit", "Apples"),
        ("Fruit", "Pears"),
        ("Fruit", "Plums"),
        ("Vegetables", "Carrots"),
        ("Vegetables", "Leeks"),
    ]
)
stock = pd.DataFrame(
    {"Mon": [120, 85, 40, 210, 64], "Tue": [96, 70, 52, 188, 71]}, index=index
)

# %%
# Height, alignment and padding with ``t.titles``
# -----------------------------------------------
# The title rows are 1.6 rows high, and each title sits at the bottom, flush
# left with less padding than the labels. ``height`` is a multiple of the default
# row height; ``pad`` is the horizontal padding, in em of the font size.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    stock,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.title_rows,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)
t.titles.set(height=1.6, ha="left", va="bottom", pad=0.2, color="#4a7ab5")

_ = plt.tight_layout()

# %%
# The same in a row style
# -----------------------
# ``title_props`` takes the keys of ``Selection.set``. Here the titles sit at the
# top of a shaded row and keep the default padding.

style = mtl.RowStyle(
    mode="titles",
    title_props={
        "fontweight": "bold",
        "facecolor": "#e3eef8",
        "height": 1.4,
        "va": "top",
    },
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    stock,
    ax=ax,
    header=mtl.booktabs,
    rows=style,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

_ = plt.tight_layout()

# %%
# Title rows on a plain index
# ---------------------------
# The same table from a plain index: ``insert_title_row`` adds a title row above
# the first selected row and returns it, and ``insert_empty_row`` adds an empty
# row, here half a row high above the second title. Both draw the grid again, so
# they come first: after ``set``, ``bold`` or a layer they raise. ``t.loc`` and
# ``t.iloc`` keep their keys; ``t.titles["Fruit"]`` selects the new title row.

plain = stock.droplevel(0)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(plain, ax=ax, header=mtl.booktabs, fontsize=11, bbox=(0, 0, 1, 1))
t.rows["Apples"].insert_title_row("Fruit")
t.rows["Carrots"].insert_title_row("Vegetables").insert_empty_row(height=0.5)
t.labels[:].set(ha="left")
t.titles.set(color="#4a7ab5")

_ = plt.tight_layout()
