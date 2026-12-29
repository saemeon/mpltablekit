"""
Data bars, icons, arrows, ratings and status
============================================

``data_bars`` draws a bar inside each cell, its length by the cell's value.
``icons`` picks an icon per cell by thresholds, and ``delta_arrows`` draws ▲ or
▼ by the sign of a change. ``ratings`` shows a number as a row of symbols and
``status`` marks a category with a symbol and a colour.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import Normalize

import mpltablekit as mtk

league = pd.DataFrame(
    {
        "Points": [41, 37, 33, 30, 26, 21, 17],
        "Goal diff": [18, 11, 6, 0, -4, -12, -19],
        "Win %": [62.5, 56.3, 50.0, 43.8, 37.5, 31.3, 18.8],
        "Change": [1, -1, 2, 0, -2, 1, -1],
    },
    index=["Rovers", "Albion", "Harbour", "United", "Athletic", "Wanderers", "Town"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
t.loc[:, "Points"].data_bars(color="#e3eef8")
t.loc[:, "Goal diff"].data_bars()
t.loc[:, "Win %"].icons(
    [35, 50], ["●", "●", "●"], colors=["#c0504d", "0.75", "#4a7ab5"]
)
t.loc[:, "Change"].delta_arrows()

_ = plt.tight_layout()

# %%
# Bars beside the numbers
# -----------------------
# With ``in_layout=True`` the bar stands beside the number and the column makes
# room for both. ``width`` sets the length of the scale, in points.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(league[["Points", "Goal diff"]], ax=ax, theme="report", fontsize=11)
t.loc[:, "Points"].data_bars(in_layout=True, width=70, color="#a9c0dd")
t.loc[:, "Goal diff"].data_bars(in_layout=True, width=70, color="#a9c0dd")

_ = plt.tight_layout()

# %%
# One colour scale for several marks
# ----------------------------------
# ``heat``, ``data_bars`` and ``icons`` take a colormap and a ``norm``. With the
# same two, a colour means the same value everywhere, and one colorbar explains
# them all. The scale of a verb is the ``mappable`` of its layer group.

visitors = pd.DataFrame(
    {
        "Spring": [82, 64, 35, 58, 21],
        "Summer": [91, 70, 48, 44, 30],
        "Year": [87, 66, 41, 52, 26],
        "Target": [84, 71, 45, 60, 33],
    },
    index=["Library", "Pool", "Museum", "Theatre", "Archive"],
)
scale = {"cmap": "YlGnBu", "norm": Normalize(0, 125)}

fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.axis("off")
t = mtk.table(visitors, ax=ax, theme="report", fontsize=11)
t.loc[:, ["Spring", "Summer"]].heat(**scale)
t.loc[:, "Year"].data_bars(in_layout=True, **scale)
t.loc[:, "Target"].icons([50], ["○", "●"], in_layout=True, **scale)
bar = fig.colorbar(t.layers["heat"][-1].mappable, ax=ax, shrink=0.6)
bar.set_label("Visitors, thousand")

_ = plt.tight_layout()

# %%
# Negative values and a fixed scale
# ---------------------------------
# A selection over several columns shares one scale. With values on both sides
# of 0, each bar starts at a zero line; ``vmin`` and ``vmax`` fix the scale, so
# two tables compare. Missing values get no bar.

readings = pd.DataFrame(
    {
        "Mon": [2.4, -1.1, 0.6, None, -2.8],
        "Tue": [1.8, -0.4, 1.9, 0.3, -1.5],
        "Wed": [3.1, 0.7, -0.9, 1.2, -0.6],
        "Thu": [2.2, 1.5, -1.8, 2.6, 0.4],
    },
    index=["Lab A", "Lab B", "Lab C", "Lab D", "Lab E"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
bars = mtk.table(readings, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
bars.body.data_bars(vmin=-3, vmax=3, color="#a9c0dd")

_ = plt.tight_layout()

# %%
# Ratings and status
# ------------------
# ``ratings`` shows a number as a row of symbols, e.g. ★★★☆☆, and ``status``
# puts a symbol in a colour before the word of a category. Both write the cell
# text, so the column takes the width of the symbols.

trails = pd.DataFrame(
    {
        "Rating": [4.6, 3.2, 4.1, 2.4, 3.8],
        "Difficulty": [3, 1, 2, 1, 3],
        "Trail": ["Open", "Open", "Partly closed", "Closed", "Open"],
    },
    index=["Ridge loop", "Lake path", "Old mill", "River bank", "Summit"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
walks = mtk.table(trails, ax=ax, header=mtk.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
walks.labels[:].set(ha="left")
walks.cells[:, 1:].set(ha="left")

# Five stars, whole steps: 4.6 rounds to 5, 3.2 to 3.
walks.loc[:, ["Rating"]].ratings(color="#b8860b")
# One symbol per level, 1 to 3: easy, medium, hard.
walks.loc[:, ["Difficulty"]].ratings(scale=1, symbols="○◐●", vmin=1, vmax=3)
# A symbol per category; the colour only repeats symbol and word.
walks.loc[:, ["Trail"]].status(
    {
        "Open": ("●", "#4a7ab5"),
        "Partly closed": ("▲", "0.35"),
        "Closed": ("■", "#c0504d"),
    }
)

walks.frame.add_note("Difficulty: ○ easy, ◐ medium, ● hard. Made-up trails.")

_ = plt.tight_layout()
