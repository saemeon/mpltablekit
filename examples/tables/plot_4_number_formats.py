"""
Number formats
==============

``fmt_number`` and ``fmt_percent`` return functions that write a value with fixed
decimals, a thousands separator, an optional plus sign and a true minus sign.
Use them in ``formats`` for whole columns, or with ``set(text=...)`` for single
rows. ``na_rep`` gives missing values a symbol.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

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
t = mtl.table(
    shops,
    ax=ax,
    header=mtl.booktabs,
    formats={
        "Sales": mtl.fmt_number(1),
        "Change": mtl.fmt_percent(1, sign=True),
        "Margin": mtl.fmt_percent(1),
        "Visitors": mtl.fmt_number(0),
    },
    na_rep="[x]",
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
t.header[0, :].set(ha="right")
t.add_note("[x] Opened in October: no figures yet. Made-up data.")

_ = plt.tight_layout()

# %%
# A precision per row
# -------------------
# A formatter is a function of the cell value, so ``set(text=...)`` formats a
# selection of rows. Here each figure keeps the precision of its unit, and the
# separators follow German use.

figures = pd.DataFrame(
    {"2024": [48.62, 1310.0, 2.94], "2025": [51.07, 1442.0, 2.51]},
    index=["Revenue (EUR m)", "New customers", "Churn rate (%)"],
)
figures["Change"] = figures["2025"] - figures["2024"]

fig, ax = plt.subplots(figsize=(6, 2.2))
ax.axis("off")
t = mtl.table(figures, ax=ax, header=mtl.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
t.labels[:].set(ha="left")
t.header[0, :].set(ha="right")
# German separators: a dot for thousands and a comma as the decimal mark.
german = {"thousands": ".", "decimal": ","}
for name, decimals in zip(figures.index, [2, 0, 1], strict=True):
    t.loc[[name], ["2024", "2025"]].set(text=mtl.fmt_number(decimals, **german))
    t.loc[[name], ["Change"]].set(text=mtl.fmt_number(decimals, sign=True, **german))

_ = plt.tight_layout()
