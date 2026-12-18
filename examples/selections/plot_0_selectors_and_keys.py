"""
Three selectors: loc, iloc and cells
====================================

``t.loc`` selects by data labels, ``t.iloc`` by data positions and ``t.cells`` by drawn
positions, header rows, title rows, empty rows and empty columns included. ``t.loc``
takes any key ``DataFrame.loc`` takes, and every selection has a ``transform`` that
places plain matplotlib artists on its cells.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Ellipse, Rectangle

import mpltablelayers as mtl

# %%
# Three selectors
# ---------------
# The table shows the sales of a shop by department. The row MultiIndex gives a title
# row above each department, the key ``("_", None)`` without values gives an empty
# row, and ``empty_cols=[2]`` draws an empty column before the third quarter. Each
# selection is marked with a ``Rectangle`` on the ``transform`` of each of its cells:
# (0, 0) is the bottom left and (1, 1) the top right of the cell.

index = pd.MultiIndex.from_tuples(
    [
        ("Garden", "Seeds"),
        ("Garden", "Tools"),
        ("_", None),  # an empty row
        ("Kitchen", "Pans"),
        ("Kitchen", "Knives"),
    ]
)
sales = pd.DataFrame(
    {
        "Q1": [120, 340, None, 210, 95],
        "Q2": [410, 380, None, 190, 110],
        "Q3": [260, 300, None, 230, 140],
    },
    index=index,
    dtype=object,  # whole numbers stay ints next to the None of the empty row
)


def mark(ax, sel, color):
    """Shade and outline each selected cell, with rectangles on the cell's transform."""
    for row, col in sel.positions:
        cell = sel.table.cells[row, col]
        for fill in (True, False):
            ax.add_patch(
                Rectangle(
                    (0, 0),
                    1,
                    1,
                    transform=cell.transform,
                    fill=fill,
                    facecolor=color,
                    edgecolor=color,
                    alpha=0.25 if fill else 1,
                    lw=0 if fill else 2.5,
                )
            )


def legend(handles):
    """Return a legend entry per selection: a shaded square and its code."""
    return [
        Rectangle((0, 0), 1, 1, color=color, alpha=0.5, label=label)
        for label, color in handles
    ]


fig = plt.figure(figsize=(6, 4.2))
ax = fig.add_axes((0.02, 0.13, 0.96, 0.85))
ax.axis("off")
t = mtl.table(sales, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, empty_cols=[2])

mark(ax, t.loc[("Kitchen", "Pans"), "Q2"], "C0")
mark(ax, t.iloc[:, 0], "C1")
mark(ax, t.cells[-1, :], "C2")

fig.legend(
    handles=legend(
        [
            ('t.loc[("Kitchen", "Pans"), "Q2"]', "C0"),
            ("t.iloc[:, 0]", "C1"),
            ("t.cells[-1, :]", "C2"),
        ]
    ),
    loc="lower center",
    ncols=3,
    frameon=False,
    fontsize=9,
)

# %%
# The drawn rows and columns
# --------------------------
# ``t.spec.drawn_rows`` and ``t.spec.drawn_cols`` list each drawn row and column with
# its region and its data position. The data rows keep their positions 0 to 3 and the
# data columns 0 to 2; the header, title, empty rows and the empty column are drawn
# between them.

for drawn, track in enumerate(t.spec.drawn_rows):
    print(f"row {drawn}: {track.region.value:<6} {track.pos}")
for drawn, track in enumerate(t.spec.drawn_cols):
    print(f"col {drawn}: {track.region.value:<6} {track.pos}")

# %%
# Inserted rows shift cells, not loc and iloc
# -------------------------------------------
# The same values without the title rows and the empty row. ``loc`` and ``iloc`` select
# the same data cells on both tables; ``cells[3, 1]`` is the same drawn position, so it
# lands on a different cell.

flat = sales.dropna().droplevel(0)

fig, (left, right) = plt.subplots(1, 2, figsize=(6, 4.2))
for ax, data, title in [
    (left, flat, "data as given"),
    (right, sales, "title and empty rows"),
]:
    ax.axis("off")
    t = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    mark(ax, t.loc[t.data.index[2], "Q2"], "C0")
    mark(ax, t.iloc[0, :], "C1")
    mark(ax, t.cells[3, 1], "C2")
    ax.set_title(title, loc="left", fontsize=10)

_ = plt.tight_layout()

# %%
# A repeated key
# --------------
# The table shows a football club's matches. The club met the Lynx twice away, so the
# key ``("Away", "Lynx")`` is drawn twice; with the column ``("Goals", "for")`` it
# selects two drawn cells, and ``Selection.one()`` raises and asks for a position.

match_index = pd.MultiIndex.from_tuples(
    [
        ("Home", "Otters"),
        ("Home", "Hawks"),
        ("Home", "Lynx"),
        ("Away", "Lynx"),
        ("Away", "Lynx"),  # the same key twice
        ("Away", "Hawks"),
    ]
)
match_columns = pd.MultiIndex.from_tuples(
    [("Goals", "for"), ("Goals", "against"), ("Shots", "on target")]
)
matches = pd.DataFrame(
    [[3, 1, 7], [0, 0, 4], [2, 2, 6], [1, 3, 3], [2, 1, 5], [4, 0, 9]],
    index=match_index,
    columns=match_columns,
)

fig = plt.figure(figsize=(6, 4.2))
ax = fig.add_axes((0.02, 0.02, 0.96, 0.86))
ax.axis("off")
t = mtl.table(matches, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
sel = t.loc[("Away", "Lynx"), ("Goals", "for")]
mark(ax, sel, "C0")
ax.set_title(
    't.loc[("Away", "Lynx"), ("Goals", "for")]', family="monospace", fontsize=10
)

print("drawn positions:", sel.positions)
try:
    sel.one()
except ValueError as err:
    print("one():", err)

# %%
# Tuples, partial keys and masks
# ------------------------------
# A full tuple selects one row of the row MultiIndex, a first-level label all its
# rows, and a boolean mask the rows where it is true. Build a mask on ``t.data``, the
# data as drawn: it has one value per data row.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(matches, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
keys = {
    't.loc[("Home", "Hawks")]': (("Home", "Hawks"), "C0"),
    't.loc["Away", "Shots"]': (("Away", "Shots"), "C1"),
    't.loc[t.data[("Goals", "for")] >= 3]': (t.data[("Goals", "for")] >= 3, "C2"),
}
for key, color in keys.values():
    mark(ax, t.loc[key], color)

ax.legend(
    handles=legend([(label, color) for label, (_key, color) in keys.items()]),
    loc="upper center",
    bbox_to_anchor=(0.5, -0.02),
    ncols=1,
    frameon=False,
    fontsize=9,
)

_ = plt.tight_layout()

# %%
# Plain matplotlib artists on cells
# ---------------------------------
# A selection's ``transform`` places any matplotlib artist on table cells. Here a
# ``Rectangle`` shades the values of a row, a ``Line2D`` underlines the header, an
# ``Ellipse`` circles a cell, ``ax.annotate`` labels a header cell and a
# ``ConnectionPatch`` links a cell to its bar in a chart. The table draws the cell
# fills behind its texts, so the shade sits between fill and text.

drinks = pd.DataFrame(
    {"2024": [2.1, 3.4, 1.2, 4.0], "2025": [2.6, 3.1, 1.8, 4.4]},
    index=["Tea", "Coffee", "Cocoa", "Juice"],
)

fig, (ax, chart) = plt.subplots(1, 2, figsize=(6, 4.2), width_ratios=(3, 2))
ax.axis("off")
t = mtl.table(drinks, ax=ax, bbox=(0, 0.1, 1, 0.75), fontsize=11)

# a patch without a zorder sits above the cell fills and below the cell texts
ax.add_patch(
    Rectangle((0, 0), 1, 1, transform=t.loc["Coffee", :].transform, color="#e3eef8")
)
ax.add_line(Line2D([0, 1], [0, 0], transform=t.header[0, :].transform, color="k", lw=2))
juice = t.loc["Juice", "2025"]
ax.add_patch(
    Ellipse((0.5, 0.5), 1.2, 1.4, transform=juice.transform, fill=False, color="C3")
)
# a note above a header cell, in points from its top edge
ax.annotate(
    "forecast",
    xy=(0.5, 1),
    xycoords=t.header[0, "2025"].transform,
    xytext=(0, 20),
    textcoords="offset points",
    ha="center",
    color="C0",
    arrowprops={"arrowstyle": "->", "color": "C0"},
)

chart.barh(drinks.index, drinks["2025"], color="0.75")
chart.invert_yaxis()
chart.spines[["top", "right"]].set_visible(False)
chart.set_title("2025", fontsize=11)
fig.add_artist(
    ConnectionPatch(
        xyA=(1, 0.5),
        coordsA=juice.transform,
        xyB=(drinks.loc["Juice", "2025"], drinks.index.get_loc("Juice")),
        coordsB=chart.transData,
        color="C3",
        arrowstyle="->",
    )
)

_ = plt.tight_layout()
