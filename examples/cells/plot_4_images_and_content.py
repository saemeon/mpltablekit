"""
Images and layers that make room
================================

``images`` draws an image in each cell, chosen by the cell's value, and
``ImageLayer`` draws one image on the box of any selection. With
``in_layout=True`` or ``Layer.set_in_layout`` a layer replaces the cell text,
and its row and column make room for it. ``CellContent`` packs texts, images
and icons in one cell with matplotlib's ``offsetbox``.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize, to_rgb
from matplotlib.offsetbox import HPacker, OffsetImage, TextArea, VPacker

import mpltablekit as mtk


def stripes(*colors, horizontal=False):
    """Return a flag-like image, 9 by 6 pixels: one band per colour."""
    rgb = np.array([to_rgb(c) for c in colors])
    if horizontal:
        rows = np.repeat(rgb, 6 // len(colors), axis=0)
        return np.broadcast_to(rows[:, None, :], (6, 9, 3))
    cols = np.repeat(rgb, 9 // len(colors), axis=0)
    return np.broadcast_to(cols[None, :, :], (6, 9, 3))


badges = {
    "ROV": stripes("#4a7ab5", "#e3eef8", "#4a7ab5"),
    "ALB": stripes("#c0504d", "#e3eef8", horizontal=True),
    "HAR": stripes("#2f5f8a", "#a9c0dd", "#2f5f8a", horizontal=True),
    "UTD": stripes("#c0504d", "#f2c14e", "#c0504d"),
    "ATH": stripes("0.2", "#e3eef8", horizontal=True),
    "WAN": stripes("#f2c14e", "#4a7ab5", "#f2c14e"),
}

league = pd.DataFrame(
    {
        "Badge": ["ROV", "ALB", "HAR", "UTD", "ATH", "WAN"],
        "Played": [16, 16, 16, 15, 16, 15],
        "Points": [41, 37, 33, 30, 26, 21],
        "Goal diff": [18, 11, 6, 0, -4, -12],
    },
    index=["Rovers", "Albion", "Harbour", "United", "Athletic", "Wanderers"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
# in the layout, each badge replaces the code text of its cell
t.loc[:, "Badge"].images(badges, pad=-4, in_layout=True, interpolation="nearest")
t.loc[:, "Points"].shade(facecolor="#e3eef8")

_ = plt.tight_layout()

# %%
# One image on a selection
# ------------------------
# ``ImageLayer`` places one image on the box of a selection, as ``PatchLayer``
# places a patch. With ``aspect="auto"`` the image fills the box; a negative
# ``pad`` keeps it off the cell edges. Without a ``zorder`` an image sits above
# the cell fills and below the cell edges and texts, so a text over it stays
# readable.

rng = np.random.default_rng(7)
weather = pd.DataFrame(
    rng.normal(18, 4, size=(5, 4)).round(1),
    index=["Harbourside", "Hillcrest", "Lakeview", "Riverside", "Old Town"],
    columns=["Mon", "Tue", "Wed", "Thu"],
)

# a logo made in code: a blue disc on a transparent background
yy, xx = np.mgrid[-1:1:64j, -1:1:64j]
logo = np.zeros((64, 64, 4))
logo[..., :3] = to_rgb("#4a7ab5")
logo[..., 3] = (xx**2 + yy**2 <= 0.8).astype(float)

# a horizontal gradient from the accent blue to white
gradient = np.linspace(0, 1, 64)[None, :, None]
blue = np.array(to_rgb("#a9c0dd"))
band = blue + (1 - blue) * gradient

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
week = mtk.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = mtk.ImageLayer(week.cells[0, 0], logo, pad=-3)
_ = mtk.ImageLayer(week.loc["Lakeview", :], band, aspect="auto", pad=(0, -2))

_ = plt.tight_layout()

# %%
# Layers that make room
# ---------------------
# A layer in the layout is a content layer: it replaces the cell text, and its
# row and column make room for it. ``TextLayer`` and ``ImageLayer`` take
# ``in_layout=True``; ``Layer.set_in_layout`` does the same for any layer, also
# after it is made.

ports = pd.DataFrame(
    {
        "Ships": [412, 280, 155, 96],
        "Cargo (kt)": [38.2, 21.5, 12.9, 7.4],
        "Note": ["", "", "", ""],
    },
    index=["Harbourside", "Bayport", "Eastgate", "Northcliff"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
harbours = mtk.table(ports, ax=ax, header=mtk.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
harbours.cells[:, 1].set(ha="center")

# The busiest port in a larger, bold font: its row grows to the new font size.
_ = mtk.TextLayer(
    harbours.loc["Harbourside", "Ships"],
    "412",
    fontsize=18,
    fontweight="bold",
    color="#4a7ab5",
    in_layout=True,
)
# A note of three lines in its own font, put in the layout after it is made:
# its row grows to fit it.
note = mtk.TextLayer(
    harbours.loc["Bayport", "Note"],
    "Storm repairs:\nberth 4 closed\nuntil March",
    fontsize=9,
    color="0.35",
    style="italic",
)
note.set_in_layout(True)

_ = plt.tight_layout()

# %%
# Packed content in a cell
# ------------------------
# ``CellContent`` draws a box of matplotlib's ``offsetbox`` in a cell: texts
# (``TextArea``), images (``OffsetImage``) and drawings, packed side by side
# (``HPacker``) or one over the other (``VPacker``). It replaces the cell text,
# and its row and column make room for it. The texts follow the cell font
# size: a ``TextArea`` at matplotlib's default size takes the cell font size,
# one at ``size="small"`` 0.83 of it. Here each value sits over its change in a
# small grey text, and each shop name has a bar chart of its last eight weeks,
# an image made from the data.

rng = np.random.default_rng(3)
shops = ["Harbour St", "Market Sq", "Old Mill", "Station Rd", "Park Lane"]
weeks = pd.DataFrame(rng.normal(50, 12, size=(5, 8)).round(), index=shops)
sales = pd.DataFrame(
    {
        "Sales (k)": [412.5, 318.0, 276.4, 190.2, 151.7],
        "Visitors": [8120, 6930, 5410, 4020, 3380],
    },
    index=shops,
)
change = pd.DataFrame(
    {"Sales (k)": [3.1, -1.4, 6.8, 0.5, -4.2], "Visitors": [2.2, 0.8, -3.5, 1.9, -0.6]},
    index=shops,
)


def week_bars(values, height=10):
    """Return an RGBA image of one bar per value, 2 pixels wide, 1 pixel apart."""
    values = np.asarray(values, dtype=float)
    span = values.max() - values.min()
    levels = 1 + np.round((values - values.min()) / span * (height - 1)).astype(int)
    image = np.zeros((height, 3 * len(values), 4))
    for i, level in enumerate(levels):
        image[height - level :, 3 * i : 3 * i + 2] = (*to_rgb("#4a7ab5"), 1)
    return image


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    sales,
    ax=ax,
    header=mtk.booktabs,
    formats={"Sales (k)": "{:.1f}", "Visitors": "{:,}"},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
for shop in shops:
    # image beside text: the label column widens to fit both
    bars = OffsetImage(week_bars(weeks.loc[shop]), zoom=1.2)
    name = HPacker(children=[bars, TextArea(shop)], sep=5, align="center")
    _ = mtk.CellContent(t.labels[shop], name)
    for column in sales.columns:
        # value over a muted change: the row grows to fit two lines
        value = t.loc[shop, column].texts[0]
        delta = TextArea(
            f"{change.loc[shop, column]:+.1f} %".replace("-", "\u2212"),
            textprops={"color": "0.45", "size": "small"},
        )
        _ = mtk.CellContent(
            t.loc[shop, column],
            VPacker(children=[TextArea(value), delta], align="right"),
        )

_ = plt.tight_layout()

# %%
# Icons beside the text
# ---------------------
# ``icons`` and ``delta_arrows`` draw their mark at the cell edge, over the cell,
# and make no room. With ``in_layout=True`` the mark and the cell text form one
# ``CellContent``: the pair sits where the text would, and the column widens to
# fit both. With right-aligned numbers of different widths, marks beside the
# text do not line up. ``align="edge"`` puts the mark at the cell edge and keeps
# the text at its own alignment, so the arrows of "vs. normal" form a column;
# the dots of "Air score" sit beside their text.

stations = pd.DataFrame(
    {
        "Rain (mm)": [112.4, 87.9, 64.2, 140.8, 95.3, 71.6],
        "vs. normal": [18.5, -6.2, -22.7, 31.0, 4.4, -9.8],
        "Air score": [42, 71, 88, 55, 93, 64],
    },
    index=["Harbourside", "Hillcrest", "Lakeview", "Riverside", "Old Town", "Bayport"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
air = mtk.table(
    stations,
    ax=ax,
    header=mtk.booktabs,
    formats={"vs. normal": lambda v: f"{v:+.1f} %".replace("-", "\u2212")},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
air.loc[:, ["vs. normal"]].delta_arrows(in_layout=True, align="edge")
air.loc[:, ["Air score"]].icons(
    [50, 80],
    ["●", "●", "●"],
    colors=["#c0504d", "0.6", "#4a7ab5"],
    in_layout=True,
)

_ = plt.tight_layout()

# %%
# Content from the cell's own value
# ---------------------------------
# ``Selection.map`` calls a function once per cell with the cell's value, as
# ``Series.map`` does, and draws the box it returns as ``CellContent``. A
# function that returns None leaves the cell as it is. Here a note in brackets
# after a product name moves into a smaller grey text below the name.


def note_below(name):
    main, _, note = name.partition(" (")
    if not note:
        return None
    small = TextArea("(" + note, textprops={"color": "0.45", "size": "small"})
    return VPacker(children=[TextArea(main), small], align="left", sep=1)


products = pd.DataFrame(
    {
        "Product": [
            "Oat bar (new recipe)",
            "Rye loaf",
            "Seed roll (trial in two shops)",
            "Spelt bun",
            "Fruit loaf (seasonal)",
        ],
        "Units": [1240, 985, 412, 760, 538],
        "Price": [2.40, 4.80, 1.90, 1.60, 5.20],
    },
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    products.set_index("Product"),
    ax=ax,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    header=mtk.booktabs,
    rows=mtk.title_rows,
    formats={"Units": "{:,}", "Price": "{:.2f}"},
)
t.labels[:].map(note_below)

_ = plt.tight_layout()

# %%
# A function that acts on the cell
# --------------------------------
# With ``pass_cell=True`` the function gets the cell, a selection of one cell,
# and uses any verb on it: here ``shade`` marks a loss, and ``add_content`` puts
# a small unit after the number. ``apply`` calls a function on each column or row:
# here ``data_bars`` on each column, so each column has a scale of its own.


def mark_change(cell):
    if cell.value < 0:
        cell.shade("#f6dedc")
    unit = TextArea("pts", textprops={"color": "0.5", "size": "small"})
    number = TextArea(cell.text)
    cell.add_content(HPacker(children=[number, unit], align="baseline", sep=2))


branches = pd.DataFrame(
    {
        "Visitors": [5200, 3100, 4400, 1900],
        "Orders": [310, 280, 190, 120],
        "Change": [1.8, -0.6, 2.4, -1.1],
    },
    index=["Harbour", "Station", "Old town", "Campus"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    branches,
    ax=ax,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    header=mtk.booktabs,
    formats={
        "Visitors": "{:,}",
        "Change": mtk.fmt_number(1, sign=True),
    },
)
t.loc[:, ["Visitors", "Orders"]].apply(mtk.data_bars, axis=0, vmin=0)
t.loc[:, "Change"].map(mark_change, pass_cell=True)

_ = plt.tight_layout()

# %%
# A second line and a part of the cell
# ------------------------------------
# ``two_line`` writes a smaller line under each text, here a column of the data.
# ``inset`` selects a part of each cell, so the next verb draws only there: a
# stripe at the left edge, coloured by the value, and a dot in a corner.

sites = pd.DataFrame(
    {
        "Manager": ["A. Reed", "B. Stone", "C. Brook", "D. Hill"],
        "Visitors": [5200, 3100, 4400, 1900],
        "Rating": [4.6, 3.9, 4.4, 3.2],
    },
    index=["Harbour", "Station", "Old town", "Campus"],
)
opened = ["since 2009", "since 2016", "since 2012", "since 2021"]

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(sites, ax=ax, theme="report", bbox=(0, 0, 1, 1), fontsize=11)
t.labels[:].bold().two_line(opened)
t.loc[:, "Visitors"].inset(5, loc="left", pad=(0, 2)).heat("Blues", Normalize(0, 6000))
best = t.loc["Harbour", "Rating"]
best.inset(5, 5, "upper right", pad=2).shade("#c0504d")

_ = plt.tight_layout()
