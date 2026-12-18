"""
Ratings and status
==================

``ratings`` shows a number as a row of symbols, e.g. ★★★☆☆, and ``status``
marks a category with a symbol and a colour before its word. Both write the
cell text, so the column takes the width of the symbols.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

trails = pd.DataFrame(
    {
        "Rating": [4.6, 3.2, 4.1, 2.4, 3.8],
        "Difficulty": [3, 1, 2, 1, 3],
        "Trail": ["Open", "Open", "Partly closed", "Closed", "Open"],
    },
    index=["Ridge loop", "Lake path", "Old mill", "River bank", "Summit"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(trails, ax=ax, header=mtl.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
t.labels[:].set(ha="left")
t.cells[:, 1:].set(ha="left")

# Five stars, whole steps: 4.6 rounds to 5, 3.2 to 3.
t.loc[:, ["Rating"]].ratings(color="#b8860b")
# One symbol per level, 1 to 3: easy, medium, hard.
t.loc[:, ["Difficulty"]].ratings(scale=1, symbols="○◐●", vmin=1, vmax=3)
# A symbol per category; the colour only repeats symbol and word.
t.loc[:, ["Trail"]].status(
    {
        "Open": ("●", "#4a7ab5"),
        "Partly closed": ("▲", "0.35"),
        "Closed": ("■", "#c0504d"),
    }
)

t.add_note("Difficulty: ○ easy, ◐ medium, ● hard. Made-up trails.")

_ = plt.tight_layout()
