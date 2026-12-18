"""
Tables aligned to charts
========================

``align_below`` puts each data column of a table under its part of the x axis, with
column edges in data units (dates included) or, without edges, between the bars.
``align_columns`` puts a table on the columns of another table, and ``align_beside``
puts each data row of a table next to its bar.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

# %%
# A table below a monthly time series
# -----------------------------------
# The chart shows the made-up daily temperature of a city over six months; the table
# below it gives the monthly rain and hours of sun. The column edges are the first
# days of the months, seven edges for six columns. The month names in the header
# replace the tick labels of the x axis.

rng = np.random.default_rng(7)
days = pd.date_range("2025-01-01", "2025-06-30", freq="D")
season = 4 + 14 * np.sin(np.pi * (days.dayofyear - 20) / 365)
temperature = season + rng.normal(0, 2.5, len(days))

edges = pd.date_range("2025-01-01", periods=7, freq="MS")
months = pd.DataFrame(
    {
        "Rain (mm)": [62, 48, 55, 71, 83, 90],
        "Sun (h)": [58, 85, 132, 160, 196, 214],
    },
    index=edges[:-1].strftime("%b"),
).T


def chart(figsize):
    """Draw the temperature with the table below it; return the axes."""
    fig, ax = plt.subplots(figsize=figsize)
    ax.plot(days, temperature, color="#4a7ab5", lw=1)
    ax.set_xlim(edges[0], edges[-1])
    ax.set_xticks(edges)
    ax.tick_params(labelbottom=False)
    ax.grid(axis="x", color="0.85")
    ax.set_ylabel("Temperature (°C)")
    t = mtl.table(months, ax=ax, fontsize=10, cellLoc="center", edges="open")
    t.header[0].rule("below")
    t.artist.auto_set_column_width([0])
    mtl.align_below(t, ax, col_edges=edges, pad=2)
    return ax


ax = chart(figsize=(6, 4.2))
_ = plt.tight_layout()

# %%
# New limits after the alignment
# ------------------------------
# The table is placed again at each layout, so limits set later still hold. Here a
# larger figure shows the year up to September: the columns get narrower and stay
# under their months, and the rows keep their height.

ax = chart(figsize=(7, 4.8))
ax.set_xlim(edges[0], pd.Timestamp("2025-09-30"))
_ = plt.tight_layout()

# %%
# Tables under monthly bars
# -------------------------
# Without ``col_edges``, ``align_below`` takes the edges halfway between the bar
# centres. The chart shows the made-up monthly sales of a shop. A second table gives
# the targets and sits under the first, on its columns: ``align_columns`` with the
# first table as ``to``.

starts = pd.date_range("2025-01-01", periods=6, freq="MS")
sales = pd.DataFrame(
    {"Orders": [310, 280, 355, 390, 420, 465], "Sales (k)": [24, 22, 29, 31, 35, 38]},
    index=starts.strftime("%b"),
).T
targets = pd.DataFrame(
    {"Target (k)": [25, 25, 28, 30, 33, 36]},
    index=starts.strftime("%b"),
).T

fig, ax_sales = plt.subplots(figsize=(6, 4.2))
ax_sales.bar(
    starts + pd.Timedelta(days=14), sales.loc["Sales (k)"], width=20, color="0.75"
)
ax_sales.tick_params(labelbottom=False)
ax_sales.set_ylabel("Sales (k)")
ax_sales.spines[["top", "right"]].set_visible(False)

t_sales = mtl.table(sales, ax=ax_sales, fontsize=10, cellLoc="center", edges="open")
t_sales.header[0].rule("below")
t_sales.artist.auto_set_column_width([0])
mtl.align_below(t_sales, ax_sales, pad=2)

t_goal = mtl.table(targets, ax=ax_sales, fontsize=10, cellLoc="center", edges="open")
t_goal.header[0].set(visible=False, height=0)
t_goal.cells[:, :].set(color="#4a7ab5")
t_goal.artist.auto_set_column_width([0])
mtl.align_columns(t_goal, t_sales, side="below", pad=0)

_ = plt.tight_layout()

# %%
# A label table beside horizontal bars
# ------------------------------------
# ``align_beside`` centres each data row on its bar: the row centres are the bar
# positions of ``ax.barh``, in the units of the y axis. The chart shows the made-up
# points of six teams in a league; the table to its left gives each team's games,
# wins and losses. The team names are the row labels of the table and the
# categories of the bars, so both use the same order.

league = pd.DataFrame(
    {
        "Played": [20, 20, 20, 20, 20, 20],
        "Won": [14, 12, 11, 9, 6, 4],
        "Lost": [3, 5, 6, 8, 11, 13],
        "Points": [45, 39, 36, 30, 21, 15],
    },
    index=["Harbour", "Rovers", "Mill Lane", "Castle", "Old Town", "Riverside"],
)

fig, ax_league = plt.subplots(figsize=(6, 4.2))
ax_league.barh(league.index, league["Points"], height=0.6, color="#4a7ab5")
ax_league.invert_yaxis()  # first team on top, as in the table
ax_league.tick_params(labelleft=False, left=False)
ax_league.set_xlabel("Points")
ax_league.spines[["top", "right"]].set_visible(False)

games = league[["Played", "Won", "Lost"]]
t_league = mtl.table(games, ax=ax_league, fontsize=10, cellLoc="center", edges="open")
t_league.header[0].rule("below")
t_league.artist.auto_set_column_width(range(4))
mtl.align_beside(t_league, ax_league, row_centers=games.index, pad=4)

_ = plt.tight_layout()
