"""
Report theme
============

``theme="report"`` turns a plain DataFrame into a finished table in one
argument: rules above and below the header and below the body, numbers
formatted and right-aligned, text left-aligned, a dash for a missing value and
the index name in the corner cell. A label over several columns stays centred
over its rule.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

# sphinx_gallery_thumbnail_number = 2

shops = pd.DataFrame(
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
shops.columns = pd.MultiIndex.from_tuples(
    [("", "City"), ("2025", "Sales"), ("2025", "Margin (%)"), ("2025", "Rating"),
     ("", "Staff")]
)  # fmt: skip

# %%
# Without a theme
# ---------------
# Each value is drawn as ``str(value)``, every cell is right-aligned, and the
# missing value is a blank.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
mtl.table(shops, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = plt.tight_layout()

# %%
# With the report theme
# ---------------------
# Integers get a thousand separator, each float column one number of decimals
# (the fewest that show every value), negatives a true minus sign. Text columns
# and the shop codes are left-aligned; each header over one column aligns like
# its column, and "2025" stays centred over its three columns. An
# argument passed to ``table`` wins over the theme, e.g. ``formats`` for one
# column or ``na_rep`` for another symbol.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
mtl.table(shops, ax=ax, theme="report", bbox=(0, 0, 1, 1), fontsize=11)
_ = plt.tight_layout()
