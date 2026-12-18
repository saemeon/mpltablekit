"""
Regional statistics
===================

Population, area and labour figures by region, with each region's districts
below it. Units sit in the headers (G6), large numbers get a thousand separator
(G5), and each column keeps one precision (G3). Indented rows group the
districts under their region (G9), whose totals come first. A value that was
not collected shows a defined symbol, not a blank (G15); footnotes define the
symbol and a term, and a source line closes the table (G14).
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("North", None),
        ("North", "Hillford"),
        ("North", "Lakeside"),
        ("North", "Northgate"),
        ("South", None),
        ("South", "Saltmarsh"),
        ("South", "Elmbridge"),
        ("South", "Redcliff"),
    ]
)
regions = pd.DataFrame(
    {
        "Population\n(thousand)": [
            1268.4,
            512.6,
            341.9,
            413.9,
            948.2,
            287.5,
            402.1,
            258.6,
        ],
        "Area\n(km²)": [6930, 2140, 3015, 1775, 5480, 1960, 1220, 2300],
        "Unemployment\n(%)": [5.2, 4.8, 6.1, 4.9, 6.8, 7.4, np.nan, 6.3],
    },
    index=index,
)
regions["Density\n(per km²)"] = (
    regions["Population\n(thousand)"] * 1000 / regions["Area\n(km²)"]
)


def unemployment(value):
    """Return the rate with one decimal."""
    return f"{value:.1f}"


fig, ax = plt.subplots(figsize=(6.4, 4.4))
ax.axis("off")
t = mtl.table(
    regions,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.indented_rows,
    formats={
        "Population\n(thousand)": "{:,.1f}",
        "Area\n(km²)": "{:,.0f}",
        "Unemployment\n(%)": unemployment,
        "Density\n(per km²)": "{:,.0f}",
    },
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.header[0, :].set(ha="right")

# Region totals: bold, so the districts read as their parts.
t.rows[[("North", None), ("South", None)]].set(fontweight="bold")

# A value not collected: a defined symbol in the cell, not a blank.
t.loc[[("South", "Elmbridge")], ["Unemployment\n(%)"]].set(text="[x]")
t.loc[[("South", "Elmbridge")], ["Unemployment\n(%)"]].add_footnote(
    "[x] Not collected: the district survey was not held in 2025."
)
t.header[0, "Unemployment\n(%)"].add_footnote(
    "Unemployment: share of the labour force aged 15 to 74."
)

t.add_note(
    "Population, area and unemployment by region, 2025",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note("Source: made-up regional register.")

_ = plt.tight_layout()
