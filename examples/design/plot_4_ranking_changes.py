"""
Ranking with changes
====================

A league table of stores, sorted by this year's score (G13). The rank and the
change against last year are numbers, right-aligned with their headers (G1); an
arrow repeats the sign of the change, in colour, so colour is not the only
signal (G10). With ten rows, very light stripes on every other row guide the
eye across the wide gap between name and numbers (G11). The definitions go in
a footnote and the source under the table (G14).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

stores = pd.DataFrame(
    {
        "Store": [
            "Harbour Street",
            "Mill Lane",
            "Station Square",
            "Oak Avenue",
            "Market Place",
            "Riverside",
            "North Park",
            "Castle Road",
            "Elm Green",
            "West Quay",
        ],
        "Score": [91.4, 89.8, 88.1, 86.5, 85.9, 84.2, 82.7, 80.3, 78.8, 75.1],
        "Rank 2024": [3, 1, 2, 7, 4, 5, 10, 6, 8, 9],
    }
)
stores.index = pd.Index(range(1, 11), name="Rank")
stores["Change"] = stores["Rank 2024"] - stores.index


def change(value):
    """Return the change of rank with a plus or a true minus; 0 as a dash."""
    if value == 0:
        return "\N{EN DASH}"
    return f"{value:+d}".replace("-", "\N{MINUS SIGN}")


fig, ax = plt.subplots(figsize=(6, 4.4))
ax.axis("off")
t = mtl.table(
    stores,
    ax=ax,
    header=mtl.booktabs,
    formats={"Score": "{:.1f}", "Change": change},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.loc[:, ["Store"]].set(ha="left")
t.header[0, ["Store"]].set(ha="left")
t.header[0, ["Score", "Rank 2024", "Change"]].set(ha="right")
# The index name is not drawn; the corner cell gets it as its text.
t.cells[0, 0].set(text="Rank", ha="right")
# A narrow change column keeps the arrow near its number.
t.loc[:, ["Change"]].set(width=5)

# Light stripes on every other row, label included.
t.rows[stores.index[1::2]].shade("#f2f2f2", per="cell")

# The arrow sits on the left of the cell; the number stays right-aligned.
t.loc[:, ["Change"]].delta_arrows(colors=("#4a7ab5", "#c0504d"))

t.add_note(
    "Store ranking by customer score, 2025",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note(
    "Score: mean rating out of 100. Change: places gained since last year.\n"
    "Source: made-up customer survey."
)

_ = plt.tight_layout()
