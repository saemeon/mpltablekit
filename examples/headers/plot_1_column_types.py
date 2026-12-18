"""
Header levels from column types
===============================

``HeaderLayout.from_columns`` turns flat columns of timestamps, intervals, split
texts and periods into header levels, with break rules that split a span.

The data keys stay as they are; only the drawn header changes. ``mtl.table`` takes the
expander as part of ``header_layout=``; with a header style and no layout, it picks the
expander from the column types (``expand_auto``).
"""

# %%
import dataclasses

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(1)


def draw(layout, data, title):
    """Draw the data with a header layout and the grouped preset."""
    fig, ax = plt.subplots(figsize=(6, 4.2))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=10, family="monospace")
    _ = mtl.table(
        data.round(1),
        ax=ax,
        header=mtl.grouped,
        header_layout=layout,
        bbox=(0, 0, 1, 0.95),
        fontsize=11,
    )


# %%
# Timestamps
# ----------
# ``expand_datetimes(levels)`` gives one header level per calendar level, here year,
# quarter and month.

columns = pd.date_range("2024-10-01", periods=6, freq="MS")
data = pd.DataFrame(
    rng.normal(size=(5, 6)),
    index=["North", "South", "East", "West", "Centre"],
    columns=columns,
)
layout = mtl.HeaderLayout.from_columns(
    data.columns, expand=mtl.expand_datetimes(("year", "quarter", "month"))
)
draw(layout, data, "expand_datetimes(('year', 'quarter', 'month'))")

_ = plt.tight_layout()

# %%
# Intervals
# ---------
# ``expand_intervals(fmt, group)`` gives one label per bin; ``group`` adds a level
# above it.

columns = pd.interval_range(0, 60, freq=10)
data = pd.DataFrame(
    rng.uniform(0, 30, size=(5, 6)),
    index=["2021", "2022", "2023", "2024", "2025"],
    columns=columns,
)
layout = mtl.HeaderLayout.from_columns(
    data.columns,
    expand=mtl.expand_intervals(
        fmt="{left}–{right}",
        group=lambda i: "under 30" if i.right <= 30 else "30 and over",
    ),
)
draw(layout, data, "expand_intervals(group=...)")

_ = plt.tight_layout()

# %%
# Text with a separator
# ---------------------
# ``expand_split(sep)`` splits text labels into levels. A label with fewer parts is
# filled with "" below. The keys stay as written, so the data is still addressed as
# ``data["Sales | Online"]``.

columns = [
    "Sales | Online",
    "Sales | Store",
    "Returns | Online",
    "Returns | Store",
    "Staff",
]
data = pd.DataFrame(
    rng.normal(2, 1, size=(5, 5)),
    index=["2021", "2022", "2023", "2024", "2025"],
    columns=columns,
)
layout = mtl.HeaderLayout.from_columns(data.columns, expand=mtl.expand_split("|"))
draw(layout, data, "expand_split('|')")

_ = plt.tight_layout()

# %%
# Period columns with the year above
# ----------------------------------
# With a header style and no layout, ``mtl.table`` turns flat ``pandas.Period``
# columns into two header levels, the year above the quarter or month. The table
# shows the made-up sales of a bike shop: quarters first, then the months of the
# last quarter. By default, the break rule ``breaks_frequency`` breaks the "2025"
# span where quarters change to months, and ``breaks_empty_labels`` keeps an empty
# label from spanning. ``dataclasses.replace`` changes a preset: here ``booktabs``
# with a bold year.

bike_columns = [
    *pd.period_range("2025Q1", periods=3, freq="Q"),
    *pd.period_range("2025-10", periods=3, freq="M"),
]
bikes = pd.DataFrame(
    [
        [120, 210, 245, 48, 35, 52],
        [85, 160, 190, 31, 22, 27],
        [60, 140, 175, 38, 30, 41],
        [310, 420, 465, 96, 88, 140],
        [150, 260, 280, 61, 47, 39],
    ],
    index=["Road", "Mountain", "Electric", "Parts", "Repairs"],
    columns=bike_columns,
)

bold_year = dataclasses.replace(mtl.booktabs, bold_levels=[0])

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=bold_year,
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()

# %%
# The computed layout
# -------------------
# ``t.spec.header`` is the ``HeaderLayout`` that the table computed. ``texts``
# holds the label of each header cell, top level first. ``spans`` lists the cells
# that each label covers; "2025" is two spans, one above the quarters and one above
# the months.

bike_layout = t.spec.header
for row in bike_layout.texts:
    print(row)
for span in bike_layout.spans:
    if span.level == 0:
        print(f"{span.label!r:10} columns {span.start_col}–{span.end_col}")

# %%
# Without break rules
# -------------------
# ``breaks=[]`` turns the break rules off: one "2025" span covers quarters and
# months alike. ``breaks`` also takes other rules, e.g. ``[mtl.breaks_frequency]``.
# The preset ``boxed`` draws a box around each header cell, so each span is easy to
# see.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    bikes,
    ax=ax,
    header=mtl.boxed,
    breaks=[],
    rows=mtl.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)

_ = plt.tight_layout()
