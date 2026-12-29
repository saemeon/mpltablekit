"""
Long texts and your own theme
=============================

Long texts wrap at the column width, are cut with an ellipsis, or turn; a theme
keeps a look for every table.
"""

# %%
import dataclasses

import matplotlib.pyplot as plt
import pandas as pd

import mpltablekit as mtk

trails = pd.DataFrame(
    {
        "Length in kilometres": [12.4, 7.9, 18.2, 5.3],
        "Highest point in metres": [1840, 1210, 2365, 960],
        "Open all year": ["no", "yes", "no", "yes"],
        "Remark": [
            "Steep start, then an easy path along the ridge",
            "Good for children, with a playground halfway",
            "Two river crossings; start early in summer",
            "Paved",
        ],
    },
    index=["Ridge walk", "Forest loop", "Three lakes", "Old mill"],
)

# %%
# Turned headers and wrapped texts
# --------------------------------
# A row grows to fit a rotated text and a text that wraps. ``rotation`` works in
# every row, not only in the header.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(trails, ax=ax, theme="report", fontsize=11)
t.header[:, :"Open all year"].set(rotation=90, ha="center")
t.header[:].set(va="bottom")
t.loc[:, :"Open all year"].set(width=3.5, ha="center")
t.loc[:, "Remark"].set(wrap=True)

_ = plt.tight_layout()

# %%
# Turned row labels
# -----------------
# A label in one cell turns as a header does. In a table with one label column per
# index level, ``group_props`` puts each outer label over all rows of its group;
# the rows grow if a turned label needs more height.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
walks = trails.drop(columns="Remark").iloc[[0, 2, 1, 3]]
walks = walks.set_axis(
    pd.MultiIndex.from_tuples(
        [
            ("Mountain", "Ridge walk"),
            ("Mountain", "Three lakes"),
            ("Valley", "Forest loop"),
            ("Valley", "Old mill"),
        ]
    )
)
groups = mtk.RowStyle("columns", group_props={"rotation": 90, "facecolor": "#e3eef8"})
t = mtk.table(walks, ax=ax, theme="report", rows=groups, fontsize=11)
t.header[:].set(wrap=True)

_ = plt.tight_layout()

# %%
# One line each
# -------------
# ``max_lines=1`` cuts a text at the column width.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(trails[["Remark", "Open all year"]], ax=ax, theme="report", fontsize=11)
t.loc[:, "Remark"].set(max_lines=1, width=16)
t.body.set(height=1.6)

_ = plt.tight_layout()

# %%
# Your own theme
# --------------
# A `Theme` holds the defaults of a table. Its ``style`` function gets the drawn
# table and does the rest. It runs again when a row is inserted, so the title row
# below still fits in. ``mtk.register_theme("blue", blue)`` would let every table
# take it as ``theme="blue"``.


def style(t):
    # the drawn header rows, with the corner cell
    header = t.cells[: t.spec.n_header, :]
    header.set(facecolor="#4a7ab5", color="white", fontweight="bold", wrap=True)
    t.rows[:].set(facecolor="#e3eef8", height=1.6)


blue = dataclasses.replace(
    mtk.report_theme, header=mtk.plain_header, fontsize=11, style=style
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(trails.drop(columns="Remark"), ax=ax, theme=blue)
t.rows["Three lakes"].insert_title_row("Mountain trails")

_ = plt.tight_layout()
