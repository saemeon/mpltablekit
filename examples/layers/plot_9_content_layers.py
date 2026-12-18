"""
Layers that make room
=====================

A layer in the layout is a content layer: it replaces the cell text, and its
row and column make room for it. ``TextLayer`` and ``ImageLayer`` take
``in_layout=True``; ``Layer.set_in_layout`` does the same for any layer.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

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
t = mtl.table(ports, ax=ax, header=mtl.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
t.cells[:, 1].set(ha="center")

# The busiest port in a larger, bold font: its row grows to the new font size.
_ = mtl.TextLayer(
    t.loc["Harbourside", "Ships"],
    "412",
    fontsize=18,
    fontweight="bold",
    color="#4a7ab5",
    in_layout=True,
)
# A note of three lines in its own font: its row grows to fit it.
_ = mtl.TextLayer(
    t.loc["Bayport", "Note"],
    "Storm repairs:\nberth 4 closed\nuntil March",
    fontsize=9,
    color="0.35",
    style="italic",
    in_layout=True,
)

_ = plt.tight_layout()
