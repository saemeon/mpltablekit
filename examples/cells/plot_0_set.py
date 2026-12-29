"""
Cell properties with set
========================

``Selection.set`` sets the properties of the selected cells, their texts and their
rows; any property can be a function of the cell value. ``bold``, ``italic`` and
``color`` are shortcuts for one text property each.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablekit as mtk

# %%
# Header, total row and edges
# ---------------------------
# The keys of ``set`` are matplotlib's: cell keys (``facecolor``, ``linewidth``,
# ``visible_edges``, ``pad``) go to the cells, text keys (``color``, ``fontweight``,
# ``ha``, ``va``, ``visible``) go to their texts, and ``height`` sets whole rows, as a
# multiple of the default row height. ``visible=False`` hides texts and keeps the
# cells.
#
# Here the header rows get 1.4 times the row height, with their texts at the bottom.
# The year labels span two columns each; a text that spans several cells counts as
# the text of each cell it covers, so ``set`` on the top header row reaches them. The
# total row gets a fill, bold texts and one thicker edge on top.

columns = pd.MultiIndex.from_product([["2025", "2026"], ["H1", "H2"]])
df = pd.DataFrame(
    [[12, 14, 15, 17], [8, 9, 9, 11], [5, 6, 7, 6], [25, 29, 31, 34]],
    index=["Tea", "Coffee", "Cocoa", "Total"],
    columns=columns,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(df, ax=ax, header=mtk.booktabs, fontsize=11, bbox=(0, 0, 1, 1))

t.cells[0:2, :].set(height=1.4, va="bottom")
t.cells[0, :].set(color="#4a7ab5", fontweight="bold")
t.rows["Total"].set(
    facecolor="#e3eef8", fontweight="bold", visible_edges="T", linewidth=1.2
)

_ = plt.tight_layout()

# %%
# Title rows
# ----------
# The title rows of a row style are inserted rows: ``t.titles`` selects them,
# title texts included. Here they are taller, with their texts at the bottom,
# so that each group starts with some space above its title.

index = pd.MultiIndex.from_tuples(
    [("Hot", "Tea"), ("Hot", "Coffee"), ("Cold", "Juice"), ("Cold", "Soda")]
)
drinks = pd.DataFrame(df.iloc[:4].to_numpy(), index=index, columns=columns)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    drinks,
    ax=ax,
    header=mtk.booktabs,
    rows=mtk.title_rows,
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

t.titles.set(height=1.6, va="bottom", color="#c0504d")

_ = plt.tight_layout()

# %%
# Properties as functions of the value
# ------------------------------------
# ``set`` takes a function for any property and calls it once per cell with the
# cell's value. The value of a body cell is its data value, of a header cell its
# column label at its level, and of a row-label cell its row label. On a selection
# with body cells, a function runs on the body cells only. A function that returns
# None leaves the cell unchanged. It also gets the missing values (NaN), as in
# pandas' ``DataFrame.map``; ``na_action="ignore"`` skips them.
#
# Here ``t.body`` gets each temperature; the missing reading is not below zero, so it
# keeps its colour. ``t.header[0, :]`` gets each label of the top header row; the text
# ``Winter`` spans three columns, and setting it on any of them sets it.
# ``t.labels[:]`` gets each city.

weather = pd.DataFrame(
    [
        [-1.5, -3.2, -0.4, 4.1],
        [2.3, 0.8, 1.9, 6.0],
        [-6.0, -8.4, np.nan, 0.5],
        [5.2, 4.6, 5.8, 9.3],
        [-0.2, -2.1, 0.3, 5.5],
    ],
    index=["Hillford", "Portmere", "Eastvale", "Southbay", "Lakeside"],
    columns=pd.MultiIndex.from_tuples(
        [("Winter", "Dec"), ("Winter", "Jan"), ("Winter", "Feb"), ("Spring", "Mar")]
    ),
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(weather, ax=ax, header=mtk.booktabs, fontsize=11, bbox=(0, 0, 1, 1))

t.body.set(color=lambda v: "#c0504d" if v < 0 else None)
t.header[0, :].set(fontweight=lambda label: "bold" if label == "Winter" else None)
t.labels[:].set(color=lambda label: "#4a7ab5" if label.endswith("vale") else None)

_ = plt.tight_layout()

# %%
# A function of the whole cell
# ----------------------------
# With ``pass_cell=True`` each function gets the cell as a selection of one cell
# instead of its value: ``cell.value``, ``cell.text`` (the text as drawn),
# ``cell.region`` and ``cell.keys()`` (its row and column keys). Here a month is
# shaded where the city was colder than in December, which needs the row key.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(weather, ax=ax, header=mtk.booktabs, fontsize=11, bbox=(0, 0, 1, 1))


def colder_than_december(cell):
    city, _month = cell.keys()[0]
    return "#e3eef8" if cell.value < weather.loc[city, ("Winter", "Dec")] else None


t.body.set(facecolor=colder_than_december, pass_cell=True)

_ = plt.tight_layout()

# %%
# Bold, italic and colour
# -----------------------
# ``bold``, ``italic`` and ``color`` set ``fontweight``, ``fontstyle`` and ``color``.
# Each takes a value for all selected cells, a mapping of cell values or a function
# of the cell value. A value that is no key of the mapping leaves the cell unchanged,
# and so does a function that returns None. ``bold(False)`` and ``italic(False)`` set
# the text back to normal. Like the other verbs, they return the selection, so calls
# chain.
#
# The rows with a late order are bold. ``Status`` takes its colour from a mapping;
# ``Open`` is no key, so it keeps the default. ``Change (%)`` is red where it is
# negative. The notes are italic and grey.

orders = pd.DataFrame(
    {
        "Status": ["Done", "Late", "Open", "Late", "Done", "Open"],
        "Change (%)": [4.2, -7.5, 1.3, -2.8, 0.0, 6.1],
        "Note": ["", "supplier delay", "", "customs", "", "new client"],
    },
    index=["Bakery", "Florist", "Bookshop", "Garage", "Pharmacy", "Café"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    orders,
    ax=ax,
    header=mtk.booktabs,
    formats={"Change (%)": mtk.fmt_number(1, sign=True)},
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

t.labels[:].set(ha="left")
t.loc[:, ["Status", "Note"]].set(ha="left")
t.header[0, ["Status", "Note"]].set(ha="left")

late = t.data["Status"] == "Late"
t.rows[late].bold()
t.loc[:, "Status"].color({"Late": "#c0504d", "Done": "0.5"})
t.loc[:, "Change (%)"].color(lambda v: "#c0504d" if v < 0 else None)
t.loc[:, "Note"].italic().color("0.4")

_ = plt.tight_layout()

# %%
# Words with a look of their own
# ------------------------------
# ``text`` also takes a list of parts: a part is a string, or a pair of a string and
# text properties. Such a text wraps, is cut by ``max_lines`` and sizes its cell as
# any other. The title, the notes and the source of the table take parts too.

bold, grey = {"fontweight": "bold"}, {"color": "0.5"}
traffic = pd.DataFrame(
    {"Change": ["+4.2 %", "-1.3 %"], "Remark": ["", ""]}, index=["North", "South"]
)

fig, ax = plt.subplots(figsize=(6, 2.4))
ax.axis("off")
t = mtk.table(traffic, ax=ax, header=mtk.booktabs, fontsize=11)
t.loc["North", "Remark"].set(
    text=[
        ("Note:", {"color": "#c0504d", **bold}),
        " with the new line, counted from March ",
        ("(provisional)", grey),
    ],
    wrap=True,
    width=20,
    ha="left",
)
t.loc["South", "Remark"].set(text=[("Strike", bold), " in May"], ha="left")
t.frame.set_title(["Passengers in ", ("2026", {"color": "#c0504d"})])
t.frame.set_source([("Source: ", bold), "made-up data"])

_ = plt.tight_layout()

# %%
# Turned texts
# ------------
# ``rotation`` turns a text, and its row grows to fit. A turned text takes parts
# too, in the header and in the group labels of a row style, and a footnote mark
# stands at the end of its last word. The text of ``span``, which draws one box
# over several cells, takes parts in the same way.

index = pd.MultiIndex.from_product([["North", "South"], ["Bus", "Tram", "Ferry"]])
lines = pd.DataFrame(
    {
        "Passengers": [310, 420, 35, 280, 390, ""],
        "Late": [12, 7, 3, 9, 11, ""],
        "Cancelled": [4, 1, 0, 2, 3, ""],
    },
    index=index,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    lines,
    ax=ax,
    header=mtk.booktabs,
    rows=mtk.RowStyle("columns", group_props={"rotation": 90}),
    fontsize=11,
)
t.header[0, "Passengers"].set(text=[("Passengers", bold), "\nper day"])
t.header[0, "Late"].set(text=[("Late", bold), "\nin per cent"])
t.header[0, "Cancelled"].set(text=[("Cancelled", bold), "\nin per cent"])
t.header[0, :].set(rotation=90, pad_top=0.5, pad_bottom=0.5)
t.header[0, "Late"].add_footnote("More than five minutes.")
t.cells[1, 0].set(text=[("N", {"color": "#c0504d", **bold}), "orth"])
t.cells[4, 0].set(text=[("S", {"color": "#4a7ab5", **bold}), "outh"])
t.loc[("South", "Ferry"), :].span(
    text=[("Closed", bold), (" until May", grey)], facecolor="#e3eef8"
)

_ = plt.tight_layout()

# %%
# Space around the texts
# ----------------------
# ``pad`` is the space at the left and the right of a text, in em. ``pad_left``,
# ``pad_right``, ``pad_top`` and ``pad_bottom`` set one side, and a row grows to fit.
# Here all rows are airy, the last one has more space above, and the names are
# indented.

visits = pd.DataFrame(
    {"Visits": [120, 95, 215], "Share": ["56 %", "44 %", "100 %"]},
    index=["North", "South", "Total"],
)

fig, ax = plt.subplots(figsize=(6, 3))
ax.axis("off")
t = mtk.table(visits, ax=ax, header=mtk.booktabs, fontsize=11)
t.cells[:, :].set(pad_top=0.4, pad_bottom=0.4)
t.labels[["North", "South"]].set(ha="left", pad_left=1.5)
t.labels["Total"].set(ha="left")
t.rows["Total"].set(pad_top=1.2, fontweight="bold")

_ = plt.tight_layout()
