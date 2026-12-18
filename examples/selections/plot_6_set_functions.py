"""
Properties as functions of the value
====================================

``Selection.set`` takes a function for any property and calls it once per cell with
the cell's value.

The value of a body cell is its data value; the value of a header cell is its column
label at its level, and the value of a row-label cell is its row label. On a selection
with body cells, a function runs on the body cells only. On a selection of header or
label cells only, it runs on their labels. A function that returns None leaves the
cell unchanged, and a cell without a value (NaN) is skipped, as in pandas'
``DataFrame.map``.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

columns = pd.MultiIndex.from_tuples(
    [("Winter", "Dec"), ("Winter", "Jan"), ("Winter", "Feb"), ("Spring", "Mar")]
)
weather = pd.DataFrame(
    [
        [-1.5, -3.2, -0.4, 4.1],
        [2.3, 0.8, 1.9, 6.0],
        [-6.0, -8.4, np.nan, 0.5],
        [5.2, 4.6, 5.8, 9.3],
        [-0.2, -2.1, 0.3, 5.5],
    ],
    index=["Hillford", "Portmere", "Eastvale", "Southbay", "Lakeside"],
    columns=columns,
)

# %%
# Negative numbers red, one header group bold
# -------------------------------------------
# ``t.loc[:, :]`` selects the body cells, so the function gets each temperature;
# the cell of the missing reading is skipped. ``t.header[0, :]`` selects the top
# header row, so the function gets each column label at that level. The text
# ``Winter`` spans three columns; setting it on any of them sets it.
# ``t.labels[:]`` selects the row-label cells, so the function gets each city.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weather, ax=ax, header=mtl.booktabs, fontsize=11, bbox=(0, 0, 1, 1))

t.loc[:, :].set(color=lambda v: "#c0504d" if v < 0 else None)
t.header[0, :].set(fontweight=lambda label: "bold" if label == "Winter" else None)
t.labels[:].set(color=lambda label: "#4a7ab5" if label.endswith("vale") else None)

_ = plt.tight_layout()

# %%
# A function of the whole cell
# ----------------------------
# With ``pass_cell=True`` each function gets the cell as a selection of one cell
# instead of its value: ``cell.value``, ``cell.text`` (the text as drawn),
# ``cell.region`` and ``cell.keys()`` (its row and column keys). Here a month is
# shaded where the city was colder than in December, which needs the row key.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(weather, ax=ax, header=mtl.booktabs, fontsize=11, bbox=(0, 0, 1, 1))


def colder_than_december(cell):
    city, _month = cell.keys()[0]
    return "#e3eef8" if cell.value < weather.loc[city, ("Winter", "Dec")] else None


t.loc[:, :].set(facecolor=colder_than_december, pass_cell=True)

_ = plt.tight_layout()
