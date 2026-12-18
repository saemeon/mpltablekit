"""
Footnotes, brackets and badges
==============================

``add_footnote`` puts a mark right after a cell's text and lists the note below
the table, numbered in reading order. ``add_bracket`` draws a square bracket or
a curly brace along one side of a selection, and ``add_badge`` writes a small
boxed text next to a cell.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

rain = pd.DataFrame(
    {
        "Jan": [62, 48, 85, 31, 57],
        "Feb": [55, 41, 77, 29, 50],
        "Mar": [60, 45, 81, 35, 54],
        "Apr": [58, 52, 70, 40, 56],
    },
    index=["Hillford", "Lakeside", "Northgate", "Saltmarsh", "Mean"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(rain, ax=ax, bbox=(0, 0.3, 1, 0.7), edges="open", fontsize=11)
t.loc["Mean", :].rule("above")

# The footnote list comes below the table; the source always stays last.
t.frame.set_source("Source: made-up readings.")

# Body, label and header cells. The body note comes first in the calls, but
# the header cell comes first in reading order, so its mark is 1.
t.loc["Northgate", "Mar"].add_footnote("Gauge replaced in March.")
t.labels["Saltmarsh"].add_footnote("Station opened in January.")
t.header[0, "Apr"].add_footnote("April: provisional.")

# The same note on two cells keeps one mark; the mark colour is a text property.
t.loc[["Hillford", "Lakeside"], "Feb"].add_footnote("Snow, as water.", color="#c0504d")

_ = plt.tight_layout()

# %%
# Symbols and alignment
# ---------------------
# ``marks="symbols"`` gives \*, †, ‡. The mark is placed on the drawn text, so
# it follows a left-aligned, centred or right-aligned text and the font size.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
marks = mtl.table(rain.iloc[:4, :3], ax=ax, bbox=(0, 0.25, 1, 0.75), fontsize=11)
marks.header[0, :].shade("#e3eef8")
# marks.artist is matplotlib's table: marks.artist[row, col] is a drawn cell.
for col, ha in enumerate(["left", "center", "right"], start=1):
    marks.artist[1, col].get_text().set_horizontalalignment(ha)
marks.artist[3, 3].get_text().set_fontsize(16)

marks.loc["Hillford", "Jan"].add_footnote("Left-aligned.", marks="symbols")
marks.loc["Hillford", "Feb"].add_footnote("Centred.")
marks.loc["Hillford", "Mar"].add_footnote("Right-aligned.")
marks.loc["Northgate", "Mar"].add_footnote("Larger font.", color="#4a7ab5")

_ = plt.tight_layout()

# %%
# Brackets, braces and badges
# ---------------------------
# Brackets and badges sit on the selection's ``transform``: they follow the
# cells, and their depth, gaps and curls stay the same size in points.

league = pd.DataFrame(
    {
        "Won": [9, 8, 6, 5, 3, 2],
        "Drawn": [2, 1, 3, 2, 4, 2],
        "Lost": [1, 3, 3, 5, 5, 8],
        "Points": [29, 25, 21, 17, 13, 8],
    },
    index=["Harbour", "Millbrook", "Eastfield", "Ridgeway", "Oakvale", "Northgate"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
# label_width (in em) leaves room for the badge inside the label cell
standings = mtl.table(
    league, ax=ax, bbox=(0, 0.02, 0.76, 0.86), edges="open", fontsize=11,
    label_width=8,
)  # fmt: skip
standings.cells[0, :].rule("below", linewidth=1)

# A curly brace over the three match columns, labelled above it.
standings.header[0, "Won":"Lost"].add_bracket(
    "above", "Matches", kind="curly", depth=8, textprops={"fontsize": 10}
)

# Square brackets on the right: the top two go up, the last one goes down.
standings.loc["Harbour":"Millbrook", :].add_bracket(
    "right", "promoted", color="#4a7ab5", textprops={"color": "#4a7ab5"}
)
standings.loc[["Northgate"], :].add_bracket(
    "right", "relegated", color="#c0504d", textprops={"color": "#c0504d"}
)

# Badges: inside the label cell (a negative offset), and next to a value.
standings.labels["Eastfield"].add_badge("new", side="left", offset=-2)
standings.loc["Ridgeway", "Points"].add_badge("−3", bbox={"facecolor": "#c0504d"})

_ = plt.tight_layout()

# %%
# A brace in the table margin
# ---------------------------
# With ``outside=True`` the bracket sits at the outer edge of the whole table,
# beside the row labels, and still spans only the selected rows.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
regions = mtl.table(
    league, ax=ax, bbox=(0.22, 0.02, 0.78, 0.96), edges="open", fontsize=11
)
regions.cells[0, :].rule("below", linewidth=1)
regions.loc["Harbour":"Eastfield", "Won"].add_bracket(
    "left", "North", kind="curly", outside=True, depth=8, labelpad=4
)
regions.loc["Ridgeway":"Northgate", "Won"].add_bracket(
    "left", "South", kind="curly", outside=True, depth=8, labelpad=4
)

_ = plt.tight_layout()
