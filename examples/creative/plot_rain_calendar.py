"""
A rain calendar
===============

A month as a table of weeks and weekdays. ``heat`` colours each day by its rain,
a verb of your own, ``day_numbers``, writes the date in the corner of each cell,
and a ring drawn by hand marks the wettest day.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize

import mpltablelayers as mtl

rng = np.random.default_rng(5)
days = pd.date_range("2026-04-01", "2026-04-30")
rain = pd.Series(rng.gamma(0.6, 6, size=len(days)).round(1), index=days)
rain[rng.random(len(days)) < 0.35] = 0.0

weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
week = (days.day + days[0].weekday() - 1) // 7
calendar = pd.DataFrame(
    np.nan, index=[f"Week {w + 1}" for w in range(5)], columns=weekdays
)
dates = calendar.copy()
for day, w, d in zip(days, week, days.weekday, strict=True):
    calendar.iat[w, d] = rain[day]
    dates.iat[w, d] = day.day

# %%
# A verb of your own
# ------------------
# ``day_numbers`` writes one small text per cell through ``TextLayer``, at the top
# left of each cell, so the rain stays the cell's own text.


def day_numbers(cell, day, **props):
    """Write a day number in the top left corner of a cell."""
    props.setdefault("fontsize", 7)
    props.setdefault("color", "0.35")
    layer = mtl.TextLayer(
        cell, f"{day:.0f}", (0, 1), offset=(3, -3), ha="left", va="top", **props
    )
    layer.set_label("day_numbers")
    return layer


# %%
# April in one table
# ------------------
# The dates come from a second frame of the same shape, so each day number goes
# on the cell with the same row and column labels.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    calendar,
    ax=ax,
    bbox=(0, 0, 1, 0.9),
    fontsize=11,
    formats=dict.fromkeys(weekdays, lambda v: "" if v == 0 else f"{v:.1f}"),
)
t.cells[:, :].set(edgecolor="white", linewidth=2)
t.header[0].set(fontweight="bold")
t.header[0, ["Sat", "Sun"]].set(color="#c0504d")
t.loc[:, :].heat(
    "Blues",
    Normalize(0, rain.max()),
    colorbar={"label": "rain in mm", "fraction": 0.04, "pad": 0.03},
)

for (w, weekday), day in dates.stack().dropna().items():
    dark = calendar.at[w, weekday] > 7
    day_numbers(t.loc[w, weekday], day, color="white" if dark else "0.35")

t.loc[:, :].where(lambda d: d > 7).set(color="white")

wettest = t.loc[:, :].where(lambda d: d == d.max().max())
with plt.rc_context({"path.sketch": (1, 60, 1.5)}):
    wettest.outline("ellipse", pad=(1, 3), edgecolor="#c0504d", linewidth=1.6)
ax.set_title("Rain in April, in mm per day", loc="left", fontsize=12)

_ = plt.tight_layout()
