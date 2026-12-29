"""
Formats, themes and the added artists
=====================================

``formats`` sets the display text of each data column, with a format string, a
function or ``mtk.fmt_number`` and ``mtk.fmt_percent``; ``na_rep`` gives missing
values a symbol. ``theme="report"`` formats and aligns a plain DataFrame in one
argument, cell texts in ``$...$`` are drawn as mathtext, and ``t.artists`` lists
what the styles and layers added.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

import mpltablekit as mtk

# %%
# Number formats
# --------------
# ``fmt_number`` and ``fmt_percent`` return functions that write a value with fixed
# decimals, a thousands separator, an optional plus sign and a true minus sign.

shops = pd.DataFrame(
    {
        "Sales": [12480.5, 8930.3, 15210.0, 4120.75, np.nan],
        "Change": [0.084, -0.021, 0.153, -0.112, np.nan],
        "Margin": [0.312, 0.287, 0.334, 0.251, 0.296],
        "Visitors": [3412, 2875, 4980, 1190, 2034],
    },
    index=["Old Town", "Harbour", "Station", "Riverside", "Airport"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    shops,
    ax=ax,
    header=mtk.booktabs,
    formats={
        "Sales": mtk.fmt_number(1),
        "Change": mtk.fmt_percent(1, sign=True),
        "Margin": mtk.fmt_percent(1),
        "Visitors": mtk.fmt_number(0),
    },
    na_rep="[x]",
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
t.header[0, :].set(ha="right")
t.loc[:, "Change"].color(lambda v: "#c0504d" if v < 0 else None)
t.add_note("[x] Opened in October: no figures yet. Made-up data.")

_ = plt.tight_layout()

# %%
# A precision per row
# -------------------
# A formatter is a function of the cell value, so ``set(text=...)`` formats a
# selection of rows. Here each figure keeps the precision of its unit, and the
# separators follow German use.

figures = pd.DataFrame(
    {
        "2024": [48.62, 31.05, 1310.0, 2.94, 212.0],
        "2025": [51.07, 32.88, 1442.0, 2.51, 219.0],
    },
    index=[
        "Revenue (EUR m)",
        "Costs (EUR m)",
        "New customers",
        "Churn rate (%)",
        "Staff",
    ],
)
figures["Change"] = figures["2025"] - figures["2024"]

fig, ax = plt.subplots(figsize=(5, 3.4))
ax.axis("off")
t = mtk.table(figures, ax=ax, header=mtk.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
t.labels[:].set(ha="left")
t.header[0, :].set(ha="right")
# German separators: a dot for thousands and a comma as the decimal mark.
german = {"thousands": ".", "decimal": ","}
for name, decimals in zip(figures.index, [2, 2, 0, 1, 0], strict=True):
    t.loc[[name], ["2024", "2025"]].set(text=mtk.fmt_number(decimals, **german))
    t.loc[[name], ["Change"]].set(text=mtk.fmt_number(decimals, sign=True, **german))

_ = plt.tight_layout()

# %%
# Without a theme
# ---------------
# Each value is drawn as ``str(value)``, every cell is right-aligned, and a missing
# value is a blank.

stores = pd.DataFrame(
    {
        "City": ["Harbourton", "Millbrook", "Oakfield", "Riverside", "Westgate"],
        "Sales": [184250, 97310, 143800, 61025, 120400],
        "Margin (%)": [12.4, 9.8, np.nan, -2.1, 7.5],
        "Rating": [4.25, 3.9, 4.5, 3.25, 4.0],
        "Staff": [24, 11, 18, 7, 15],
    },
    index=pd.Index(["H01", "M02", "O03", "R04", "W05"], name="Shop"),
)
# One label over the three result columns.
stores.columns = pd.MultiIndex.from_tuples(
    [("", "City"), ("2025", "Sales"), ("2025", "Margin (%)"), ("2025", "Rating"),
     ("", "Staff")]
)  # fmt: skip

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
mtk.table(stores, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)

_ = plt.tight_layout()

# %%
# With the report theme
# ---------------------
# ``theme="report"`` draws rules above and below the header and below the body.
# Integers get a thousand separator, each float column one number of decimals (the
# fewest that show every value), negatives a true minus sign and a missing value a
# dash. Text columns and the shop codes are left-aligned, the index name sits in the
# corner cell, and "2025" stays centred over its three columns. An argument passed to
# ``table`` wins over the theme, e.g. ``formats`` for one column.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
mtk.table(stores, ax=ax, theme="report", bbox=(0, 0, 1, 1), fontsize=11)

_ = plt.tight_layout()

# %%
# Two more themes
# ---------------
# ``"minimal"`` and ``"striped"`` format and align the values in the same way and
# change the look: thin grey lines between the rows, or every other row shaded.

fig, axs = plt.subplots(2, 1, figsize=(6, 4.6))
for ax, name in zip(axs, ["minimal", "striped"], strict=True):
    ax.axis("off")
    ax.set_title(f'theme="{name}"', loc="left", fontsize=10, family="monospace")
    mtk.table(stores, ax=ax, theme=name, bbox=(0, 0, 1, 1), fontsize=10)

_ = plt.tight_layout()

# %%
# Mathtext in cells
# -----------------
# Cell texts in ``$...$`` are drawn by matplotlib's mathtext, so formulas need no
# LaTeX installation. Here ``shade`` marks every second row: ``t.cells`` counts drawn
# rows, so the header is row 0, and it includes the label column.

formulas = pd.DataFrame(
    {
        "Formula": [
            r"$\bar{x} = \frac{1}{n}\sum_i x_i$",
            r"$s = \sqrt{\frac{1}{n-1}\sum_i (x_i - \bar{x})^2}$",
            r"$\hat{\beta} = (X^\top X)^{-1} X^\top y$",
            r"$R^2 = 1 - \frac{SS_{res}}{SS_{tot}}$",
        ]
    },
    index=["Mean", "Standard deviation", "OLS estimate", "R squared"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtk.table(
    formulas,
    ax=ax,
    header=mtk.booktabs,
    rows=mtk.indented_rows,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    cellLoc="center",
)
for row in (2, 4):
    t.cells[row, :].shade(facecolor="#e3eef8")

_ = plt.tight_layout()

# %%
# Whole rows and a format function
# --------------------------------
# ``t.rows`` selects whole drawn rows, row labels included, by the keys of the
# index. A function in ``formats`` writes the goal difference with a sign.

index = pd.MultiIndex.from_tuples(
    [
        ("North", "Harbour FC"),
        ("North", "Ridge United"),
        ("North", "Mill Town"),
        ("South", "Coast Rovers"),
        ("South", "Valley Athletic"),
        ("South", "Old Bridge"),
    ]
)
league = pd.DataFrame(
    {
        "Played": [12, 12, 12, 12, 12, 12],
        "Points": [28, 21, 13, 25, 17, 9],
        "Win rate": [0.75, 0.5, 0.25, 0.667, 0.417, 0.167],
        "Goal diff.": [14, 3, -6, 9, -1, -12],
    },
    index=index,
)
league_formats = {"Win rate": "{:.0%}", "Goal diff.": lambda v: f"{v:+d}"}


def draw_league(ax):
    """Draw the league table with title rows, booktabs rules and two layers."""
    t = mtk.table(
        league,
        ax=ax,
        header=mtk.booktabs,
        rows=mtk.title_rows,
        formats=league_formats,
        bbox=(0, 0, 1, 1),
        fontsize=11,
    )
    # the leader of each division: one shade per row, since a selection's box
    # would also cover the rows between them
    for leader in [("North", "Harbour FC"), ("South", "Coast Rovers")]:
        t.rows[leader].shade("#e3eef8")
    t.add_note("Made-up data.")
    return t


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
_ = draw_league(ax)

_ = plt.tight_layout()

# %%
# The added artists
# -----------------
# ``t.artists`` lists the rules and title texts of the styles and the artists of
# the layers, in drawing order. Each is a plain matplotlib artist: here texts and
# lines turn red and patches pink. What stays black, the back end drew.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = draw_league(ax)
for artist in t.artists:
    if isinstance(artist, Patch):
        artist.set_facecolor("#f6d3d3")
    else:
        artist.set_color("#c0504d")
print(len(t.artists), "artists:", sorted({type(a).__name__ for a in t.artists}))

_ = plt.tight_layout()
