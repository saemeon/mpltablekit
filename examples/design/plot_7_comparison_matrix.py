"""
Comparison matrix
=================

Four suppliers rated on five weighted criteria. Ratings are symbols with a
defined key, not colours (G10), centred in their columns; the weights are
numbers, right-aligned (G1). The criteria keep the order of the tender (G13),
and the weighted score is the total row, under a rule and in bold (G12). The
recommended supplier is outlined, a single quiet highlight (G10), and white
space, not a grid, separates the cells (G8).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

weights = pd.Series(
    [30, 25, 20, 15, 10],
    index=["Price", "Quality", "Delivery time", "Support", "Sustainability"],
)
scores = pd.DataFrame(
    {
        "A": [3, 2, 2, 1, 2],
        "B": [2, 3, 3, 2, 3],
        "C": [1, 3, 2, 3, 1],
        "D": [2, 1, 3, 2, 2],
    },
    index=weights.index,
)
total = scores.mul(weights, axis=0).sum() / 100

# One numeric frame: the weights, the ratings and the weighted score as the
# total row. The ratings show as symbols, the total as a number.
ratings = pd.concat(
    {
        "": weights.rename("Weight (%)").to_frame(),
        "Supplier": scores.astype(float),
    },
    axis=1,
)
ratings.loc["Weighted score"] = [100, *total]
suppliers = [("Supplier", name) for name in scores.columns]


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    ratings,
    ax=ax,
    header=mtl.booktabs,
    formats={("", "Weight (%)"): "{:.0f}", **dict.fromkeys(suppliers, "{:.2f}")},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
# Ratings 1 to 3 as one symbol each: weak, adequate, strong.
t.loc[weights.index, suppliers].ratings(scale=1, symbols="○◐●", vmin=1, vmax=3)
t.labels[:].set(ha="left")
t.header[1, [("", "Weight (%)")]].set(ha="right")
t.loc[:, suppliers].set(ha="center")
t.loc[["Weighted score"], [("", "Weight (%)")]].set(ha="right")

t.rows[["Weighted score"]].bold().rule("above", linewidth=0.6)
t.cells[:, :].set(height=1.15)

# One quiet highlight: the recommended supplier, its letter to its total.
t.cells[1:, 3].outline(per="box", edgecolor="#4a7ab5", linewidth=1.5, pad=-1)

t.frame.set_title("Supplier comparison: Supplier B scores highest")
t.frame.add_note(
    "○ weak, ◐ adequate, ● strong. Score: ratings 1 to 3, weighted. "
    "Outlined: recommended."
)
t.frame.set_source("Source: made-up tender.")

# Two passes: the first sizes the table, the second wraps the note at the
# table's final width.
plt.tight_layout()
_ = plt.tight_layout()
