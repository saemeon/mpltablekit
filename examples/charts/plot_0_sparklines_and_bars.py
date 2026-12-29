"""
Sparklines, bars and ranges in a column
=======================================

``t.plot`` draws one small chart in each cell of a column: ``cell_sparkline`` for
a sequence, ``cell_bar`` for a number and ``cell_range`` for a low, a high and a
mean. The axes share their scale, so the charts compare across rows;
``sharey=False`` gives each chart its own scale.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablekit as mtk

rng = np.random.default_rng(7)
cities = ["Northvale", "Bayside", "Sunford", "Highmoor", "Southport"]
base = np.array([9.0, 11.5, 15.0, 5.5, 17.0])
season = 8 * np.sin(np.linspace(-np.pi / 2, 3 * np.pi / 2, 12))
monthly = base[:, None] + season + rng.normal(0, 1, (5, 12))
weather = pd.DataFrame(
    {
        "Mean (°C)": monthly.mean(axis=1).round(1),
        "Max (°C)": monthly.max(axis=1).round(1),
        "Year": list(monthly),
    },
    index=cities,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = t.plot("Year", mtk.cell_sparkline, pad=(-6, -4), color="#c0504d")

_ = plt.tight_layout()

# %%
# Each line on its own scale
# --------------------------
# With ``sharey=False`` each line fills its cell: the shape of the year shows,
# the level does not.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtk.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = u.plot("Year", mtk.cell_sparkline, sharey=False, pad=(-6, -4), color="#c0504d")

_ = plt.tight_layout()

# %%
# Bars and ranges
# ---------------
# ``cell_bar`` draws one bar per row. The bars share one scale, so their lengths
# compare across rows. The last column shows the range of the daily sales with
# ``cell_range``: from the lowest to the highest day, with a dot at the mean.

sales = pd.DataFrame(
    {
        "Sales (k)": [42.0, 35.5, 28.1, 19.4, 12.8, 7.3],
        "Share": [42.0, 35.5, 28.1, 19.4, 12.8, 7.3],
        "Daily (k)": [
            (0.9, 2.1, 1.4),
            (0.6, 1.9, 1.2),
            (0.5, 1.4, 0.9),
            (0.3, 1.1, 0.6),
            (0.2, 0.7, 0.4),
            (0.1, 0.5, 0.2),
        ],
    },
    index=["Bakery", "Produce", "Dairy", "Drinks", "Snacks", "Household"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(sales, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = t.plot("Share", mtk.cell_bar, pad=(-4, 0), color="#4a7ab5")
_ = t.plot("Daily (k)", mtk.cell_range, pad=(-8, 0), color="#6a6a6a")

_ = plt.tight_layout()

# %%
# Dots on one scale
# -----------------
# ``cell_dot`` marks one value per row. A dot shows the place on a scale, so the
# scale need not start at zero as for a bar. ``xlim`` of the axes sets the scale.

ratings = pd.DataFrame(
    {"Rating": [4.6, 4.1, 3.8, 4.4, 3.5], "1 to 5": [4.6, 4.1, 3.8, 4.4, 3.5]},
    index=["Harbour", "Station", "Old town", "Market", "Airport"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(ratings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
for dots in t.plot("1 to 5", mtk.cell_dot, pad=(-8, 0), color="#4a7ab5", markersize=8):
    dots.set_xlim(1, 5)

_ = plt.tight_layout()

# %%
# Estimates, changes, distributions and shares
# --------------------------------------------
# ``cell_interval`` draws an estimate with its confidence interval and a line at
# 0, as a forest plot does. ``cell_dumbbell`` joins two values, here before and
# after. ``cell_hist`` counts a sequence; a ``range`` gives every cell the same
# bins. ``cell_donut`` shows a share of a whole.

trial = pd.DataFrame(
    {
        "Effect": [(0.1, 0.7, 0.4), (-0.2, 0.3, 0.05), (-0.8, -0.2, -0.5)],
        "Before, after": [(52, 61), (48, 49), (57, 46)],
        "Scores": [rng.normal(m, 9, 150) for m in (61, 49, 46)],
        "Done": [0.92, 0.64, 0.35],
    },
    index=["Course A", "Course B", "Course C"],
)

fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.axis("off")
t = mtk.table(trial, ax=ax, theme="report", bbox=(0, 0, 1, 1), fontsize=11)
t.header[:].set(ha="center")
t.header[:].set(height=0.6)
t.plot("Effect", mtk.cell_interval, pad=(-6, 0), color="#4a7ab5")
t.plot("Before, after", mtk.cell_dumbbell, pad=(-10, 0), colors=("0.6", "#4a7ab5"))
t.plot("Scores", mtk.cell_hist, pad=(-10, -12), range=(20, 90), color="#a9c0dd")
_ = t.plot("Done", mtk.cell_donut, pad=(-10, -14), color="#4a7ab5")

_ = plt.tight_layout()
