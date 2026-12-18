"""
Row styles
==========

The presets ``indented_rows``, ``title_rows`` and ``label_columns`` and a
``RowStyle`` of your own draw the same row MultiIndex in four ways. ``t.rows``
selects whole drawn rows, for example to fill every other row with zebra stripes.

A row such as ``("North", None)`` is a parent of the rows below it; a first-level
label without a row of its own, such as ``"Guests"``, is a title. A row
``("_", None)`` without values is an empty row.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("North", None),
        ("North", "Lions"),
        ("North", "Hawks"),
        ("South", None),
        ("South", "Otters"),
        ("South", "Wolves"),
        ("_", None),
        ("Guests", "Comets"),
    ]
)
league = pd.DataFrame(
    {
        "Won": [15, 9, 6, 13, 8, 5, None, 3],
        "Lost": [9, 3, 6, 11, 4, 7, None, 5],
        "Points": [45, 27, 18, 39, 24, 15, None, 9],
    },
    index=index,
)
whole = dict.fromkeys(league.columns, mtl.fmt_number(0))

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    league,
    ax=ax,
    header=mtl.plain_header,
    rows=mtl.indented_rows,
    formats=whole,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
_ = plt.tight_layout()

# %%
# Three presets and a custom style
# --------------------------------
# ``indented_rows`` indents each level by 1 em, ``title_rows`` draws each
# first-level label as a bold title and does not indent below it, and
# ``label_columns`` draws one label column per level, each outer label once
# at the top of its rows, as a pivot table does. The last ``RowStyle`` has a
# wider indent, bold parent rows, shaded title rows and a half-height empty row.
custom = mtl.RowStyle(
    indent=2.0,
    parent_bold=True,
    title_props={"fontweight": "bold", "facecolor": "0.92"},
    empty_row_height=0.5,
)
styles = {
    "indented_rows": mtl.indented_rows,
    "title_rows": mtl.title_rows,
    "label_columns": mtl.label_columns,
    "RowStyle(indent=2.0, ...)": custom,
}
fig, axs = plt.subplots(2, 2, figsize=(9, 6.6))
for ax, (name, style) in zip(axs.flat, styles.items(), strict=True):
    ax.axis("off")
    ax.set_title(name, loc="left", fontsize=11, family="monospace")
    t = mtl.table(
        league,
        ax=ax,
        header=mtl.plain_header,
        rows=style,
        formats=whole,
        bbox=(0, 0, 1, 0.94),
        fontsize=10,
    )

_ = plt.tight_layout()

# %%
# Zebra stripes
# -------------
# ``t.rows[::2].set(facecolor=...)`` fills every other row, so the eye can follow
# a long row across the table. ``t.rows`` selects whole drawn rows, the row
# labels included, and takes any key ``Series.loc`` takes. ``set`` gives the
# cells a fill; the texts stay as they are. The table shows the departures of a
# made-up train station.

departures = pd.DataFrame(
    {
        "To": ["Lakeside", "Hillford", "Old Harbour", "Northgate", "Lakeside",
               "Millbrook", "Hillford", "Old Harbour"],
        "Platform": [3, 1, 4, 2, 3, 5, 1, 4],
        "Stops": [6, 11, 4, 9, 6, 14, 11, 4],
        "Minutes": [42, 75, 28, 61, 42, 96, 75, 28],
    },
    index=["07:05", "07:20", "07:32", "07:45", "08:05", "08:12", "08:20", "08:32"],
)  # fmt: skip

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(departures, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
_ = t.rows[::2].set(facecolor="#e3eef8")
t.header[0].rule("below")

_ = plt.tight_layout()

# %%
# Stripes by group
# ----------------
# A boolean mask with one value per row stripes groups of rows: here each block of
# two departures, so the stripes follow the half hours.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(departures, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
in_block = np.arange(len(departures)) // 2 % 2 == 0
_ = t.rows[in_block].set(facecolor="#e3eef8")
t.header[0].rule("below")

_ = plt.tight_layout()
