"""
Tables under monthly bars on a date axis
========================================

``align_columns`` puts each data column of a table between two edges in any
coordinate system: the data of an axes, the columns of another table or the
figure. Without edges, the columns follow the bars drawn on the axis.

The chart shows the made-up monthly sales of a shop as bars on a date axis. The
first table sits under the bars: ``align_below`` without ``col_edges`` takes the
edges halfway between the bar centres. The second table gives the targets and sits
under the first, on its columns: ``align_columns`` with the first table as ``to``.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

months = pd.date_range("2025-01-01", periods=6, freq="MS")
sales = pd.DataFrame(
    {"Orders": [310, 280, 355, 390, 420, 465], "Sales (k)": [24, 22, 29, 31, 35, 38]},
    index=months.strftime("%b"),
).T
targets = pd.DataFrame(
    {"Target (k)": [25, 25, 28, 30, 33, 36]},
    index=months.strftime("%b"),
).T

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.bar(months + pd.Timedelta(days=14), sales.loc["Sales (k)"], width=20, color="0.75")
ax.tick_params(labelbottom=False)
ax.set_ylabel("Sales (k)")
ax.spines[["top", "right"]].set_visible(False)

t = mtl.table(sales, ax=ax, fontsize=10, cellLoc="center", edges="open")
t.header[0].rule("below")
t.artist.auto_set_column_width([0])
mtl.align_below(t, ax, pad=2)

goal = mtl.table(targets, ax=ax, fontsize=10, cellLoc="center", edges="open")
goal.header[0].set(visible=False, height=0)
goal.cells[:, :].set(color="#4a7ab5")
goal.artist.auto_set_column_width([0])
mtl.align_columns(goal, t, side="below", pad=0)

_ = plt.tight_layout()
