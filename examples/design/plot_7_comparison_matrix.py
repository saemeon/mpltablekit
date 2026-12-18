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

# Ratings show as symbols, the total as a number: one text column per supplier.
symbols = {1: "○", 2: "◐", 3: "●"}
texts = scores.apply(lambda column: column.map(symbols))
texts.loc["Weighted score"] = [f"{value:.2f}" for value in total]
ratings = pd.concat(
    {
        "": pd.DataFrame({"Weight (%)": [*weights, 100]}, index=texts.index),
        "Supplier": texts,
    },
    axis=1,
)
suppliers = [("Supplier", name) for name in scores.columns]


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    ratings,
    ax=ax,
    header=mtl.booktabs,
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
t.header[1, [("", "Weight (%)")]].set(ha="right")
t.loc[:, suppliers].set(ha="center")
t.loc[["Weighted score"], [("", "Weight (%)")]].set(ha="right")

t.rows[["Weighted score"]].set(fontweight="bold").rule("above", linewidth=0.6)
t.cells[:, :].set(height=1.15)

# One quiet highlight: the recommended supplier, its letter to its total.
t.cells[1:, 3].outline(per="box", edgecolor="#4a7ab5", linewidth=1.5, pad=-1)

t.add_note(
    "Supplier comparison: Supplier B scores highest",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note(
    "○ weak, ◐ adequate, ● strong. Score: ratings 1 to 3, weighted.\n"
    "Outlined: recommended. Source: made-up tender."
)

_ = plt.tight_layout()
