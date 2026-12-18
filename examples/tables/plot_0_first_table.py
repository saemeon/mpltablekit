"""
A table from a DataFrame
========================

``mtl.table`` draws a DataFrame on an axes: the index becomes the row labels and the
columns the header.

The table shows the made-up visitors of five museums by season, in thousands.
``theme="report"`` draws rules above and below the header and at the bottom, aligns
text left and numbers right, and formats the numbers. ``formats`` sets the display
text of one column, here with ``mtl.fmt_percent``. ``t.frame`` adds a title and a
source line, and ``bold`` marks the busiest museum.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

visitors = pd.DataFrame(
    {
        "Spring": [42.1, 28.4, 19.7, 11.2, 8.9],
        "Summer": [61.5, 40.2, 33.8, 14.6, 12.1],
        "Autumn": [38.0, 25.9, 21.4, 12.8, 9.4],
        "Winter": [29.3, 19.1, 15.0, 10.3, 6.7],
        "Change": [0.042, -0.013, 0.087, 0.021, -0.035],
    },
    index=pd.Index(["Art", "Science", "History", "Design", "Toys"], name="Museum"),
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    visitors,
    ax=ax,
    theme="report",
    formats={"Change": mtl.fmt_percent(1, sign=True)},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.rows["Art"].bold()
t.loc[:, "Change"].color(lambda v: "#c0504d" if v < 0 else None)
t.frame.set_title("Museum visitors by season, in thousands")
t.frame.set_source("Change on last year. Made-up data.")

_ = plt.tight_layout()

# %%
# The defaults
# ------------
# Without ``theme=`` or ``header=``, the table has matplotlib's look: a box around
# each cell, every value as ``str(value)``.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
_ = mtl.table(visitors, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

_ = plt.tight_layout()
