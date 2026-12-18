"""
Calendars
=========

Three calendars drawn as tables: a month of rain with ``heat``, a verb of your own
and a hand-drawn ring; eighty years of weeks with ``shade``, ``outline`` and
``annotate``; and a weekly timetable whose courses are ``span`` boxes.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize

import mpltablelayers as mtl

# %%
# A rain calendar
# ---------------
# A month as a table of weeks and weekdays. ``heat`` colours each day by its rain,
# a verb of your own, ``day_numbers``, writes the date in the corner of each cell,
# and a ring drawn by hand marks the wettest day.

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

# %%
# A life calendar
# ---------------
# Eighty years of fifty-two weeks each as a table of 52 rows and 80 columns: one
# column per year, one row per week. One ``shade`` covers the years lived, a second
# one the weeks of the current year; ``outline`` circles this week and
# ``annotate`` points at it.

N_YEARS, N_WEEKS = 80, 52
age_years, age_weeks = 36, 11  # a made-up age: 36 years and 11 weeks

weeks = pd.DataFrame("", index=range(1, N_WEEKS + 1), columns=range(N_YEARS))

fig, ax_life = plt.subplots(figsize=(6, 4.2))
ax_life.axis("off")
t_life = mtl.table(weeks, ax=ax_life, bbox=(0, 0, 1, 0.94), fontsize=3)
# thin grey cell edges, so the weeks to come show as an empty grid; the year and
# week numbers are too small to read, so they are hidden
for (row, col), cell in t_life.artist.get_celld().items():
    cell.set_edgecolor("0.8")
    cell.set_linewidth(0.3)
    if row == 0 or col == 0:
        cell.get_text().set_visible(False)

lived = "#4a7ab5"
t_life.iloc[:, :age_years].shade(facecolor=lived)
t_life.iloc[:age_weeks, age_years].shade(facecolor=lived)
now = t_life.iloc[age_weeks, age_years]
now.outline("circle", pad=1.5, edgecolor="#c0504d", linewidth=1.5)
now.annotate(
    "this week",
    xy=(1, 0.5),
    xytext=(40, -12),
    textcoords="offset points",
    va="center",
    color="#c0504d",
    fontsize=10,
    fontweight="bold",
    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1},
    arrowprops={"arrowstyle": "->", "color": "#c0504d"},
)
ax_life.set_title("80 years × 52 weeks, one column per year", loc="left", fontsize=11)

_ = plt.tight_layout()

# %%
# A weekly timetable
# ------------------
# ``span`` draws one cell over a block of cells, so a course of two or three hours
# fills one box with one label. The table itself is a grid of empty cells: one row
# per hour, one column per day, so no value is hidden below the spans.
# ``t.loc[first:last, day]`` selects the hours of a course, both ends included, as
# a label slice in pandas. The courses of a made-up community centre fill the week.

workdays = ["Mon", "Tue", "Wed", "Thu", "Fri"]
hours = [f"{h:02d}:00" for h in range(9, 17)]
grid = pd.DataFrame("", index=hours, columns=workdays)

# (day, first and last hour slot, course, kind); a slot is the hour from its label
courses = [
    ("Mon", "09:00", "10:00", "Yoga", "move"),
    ("Mon", "13:00", "15:00", "Pottery", "make"),
    ("Tue", "10:00", "11:00", "Chess club", "learn"),
    ("Tue", "14:00", "16:00", "Choir", "make"),
    ("Wed", "09:00", "11:00", "Pottery", "make"),
    ("Wed", "15:00", "16:00", "Yoga", "move"),
    ("Thu", "11:00", "13:00", "Spanish", "learn"),
    ("Thu", "14:00", "15:00", "Chess club", "learn"),
    ("Fri", "09:00", "10:00", "Yoga", "move"),
    ("Fri", "12:00", "16:00", "Repair café", "make"),
]
looks = {
    "move": {"facecolor": "#4a7ab5", "color": "white"},
    "make": {"facecolor": "#e3eef8", "color": "0.15"},
    "learn": {"facecolor": "#c0504d", "color": "white"},
}

fig, ax_week = plt.subplots(figsize=(6, 4.2))
ax_week.axis("off")
t_week = mtl.table(grid, ax=ax_week, bbox=(0, 0, 1, 1), fontsize=11, cellLoc="center")
_ = t_week.cells[:, :].set(edgecolor="0.85")
_ = t_week.labels[:].set(va="top")

for day, first, last, course, kind in courses:
    t_week.loc[first:last, day].span(
        course, edgecolor="white", linewidth=2, fontsize=10, **looks[kind]
    )

_ = plt.tight_layout()
