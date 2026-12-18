"""
Axes over a span, win/loss strips and bullet charts
===================================================

``add_axes`` on a selection of several cells gives one axes over their box.
``cell_winloss`` and ``cell_bullet`` are ready-made plot functions for ``t.plot``:
a strip of results and a bar against a target.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "R1": [3, 3, 1, 0, 1],
        "R2": [3, 1, 3, 3, 0],
        "R3": [1, 3, 0, 3, 1],
        "R4": [3, 0, 3, 1, 0],
    },
    index=["Rovers", "Albion", "United", "Town", "Athletic"],
)
points = league.sum(axis=1)

# %%
# One axes over a column
# ----------------------
# Here an empty column (``empty_cols``) holds one bar chart over all body rows:
# with y limits from -0.5 to the number of rows less 0.5, inverted, bar ``i``
# sits in row ``i``.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, empty_cols=[4])
t.cells[0, 5].span("Points")

# ``t.cells`` selects by drawn positions: row 0 is the header, column 5 the empty
# column after the label column and the four rounds.
bars = t.cells[1:, 5].add_axes(pad=(-6, 0))
bars.barh(range(len(points)), points, height=0.6, color="#4a7ab5")
bars.set_ylim(len(points) - 0.5, -0.5)
bars.set_xlim(0, 14)
for i, value in enumerate(points):
    bars.text(value + 0.3, i, f"{value}", va="center", fontsize=10)

_ = plt.tight_layout()

# %%
# Win/loss strips and bullet charts
# ---------------------------------
# ``cell_winloss`` draws one bar per result: up for a win, down for a loss, none
# for a draw. ``cell_bullet`` draws a bar against a target mark, over grey ranges
# from poor to good. The table shows a made-up five-a-side league: the last ten
# results of each team (+1 a win, -1 a loss, 0 a draw) and its points against the
# points the team set as its season goal.

results = pd.DataFrame(
    {
        "Pts": [24, 21, 17, 14, 11, 7],
        "Last 10": [
            [1, 1, 0, 1, 1, -1, 1, 1, 0, 1],
            [1, -1, 1, 1, 0, 1, 1, -1, 1, 0],
            [0, 1, -1, 1, 1, -1, 0, 1, -1, 1],
            [-1, 1, 0, -1, 1, 1, -1, 0, -1, 1],
            [-1, -1, 1, 0, -1, 1, -1, 0, 1, -1],
            [-1, 0, -1, -1, 1, -1, -1, 0, -1, -1],
        ],
        # (points, season goal) per team
        "Goal": [(24, 22), (21, 24), (17, 15), (14, 18), (11, 12), (7, 10)],
    },
    index=["Rovers", "Comets", "Harriers", "Otters", "Pilots", "Wanderers"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(results, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
t.header[0].rule("below")
_ = t.header[0, ["Last 10", "Goal"]].set(ha="center")

_ = t.plot(
    "Last 10", mtl.cell_winloss, pad=(-6, -6), color="#4a7ab5", loss_color="#c0504d"
)
_ = t.plot("Goal", mtl.cell_bullet, pad=(-6, -7), ranges=(10, 20, 30), color="#4a7ab5")

_ = plt.tight_layout()
