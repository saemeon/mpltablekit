"""
Bold, italic and colour
=======================

``bold``, ``italic`` and ``color`` are shortcuts for one property of ``set`` each:
``fontweight``, ``fontstyle`` and ``color``.

Each takes a value for all selected cells, a mapping of cell values or a function of
the cell value. A value that is no key of the mapping leaves the cell unchanged, and
so does a function that returns None. ``bold(False)`` and ``italic(False)`` set the
text back to normal. Like the other verbs, they return the selection, so calls chain.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

orders = pd.DataFrame(
    {
        "Status": ["Done", "Late", "Open", "Late", "Done", "Open"],
        "Change (%)": [4.2, -7.5, 1.3, -2.8, 0.0, 6.1],
        "Note": ["", "supplier delay", "", "customs", "", "new client"],
    },
    index=["Bakery", "Florist", "Bookshop", "Garage", "Pharmacy", "Café"],
)

# %%
# A value, a mapping and a function
# ---------------------------------
# The rows with a late order are bold. ``Status`` takes its colour from a mapping;
# ``Open`` is no key, so it keeps the default. ``Change (%)`` is red where it is
# negative: the function returns None for the other cells. The notes are italic.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    orders,
    ax=ax,
    header=mtl.booktabs,
    formats={"Change (%)": "{:+.1f}"},
    fontsize=11,
    bbox=(0, 0, 1, 1),
)

t.labels[:].set(ha="left")
t.loc[:, ["Status", "Note"]].set(ha="left")
t.header[0, ["Status", "Note"]].set(ha="left")

late = t.data["Status"] == "Late"
t.rows[late].bold()
t.loc[:, "Status"].color({"Late": "#c0504d", "Done": "0.5"})
t.loc[:, "Change (%)"].color(lambda v: "#c0504d" if v < 0 else None)
t.loc[:, "Note"].italic().color("0.4")

_ = plt.tight_layout()
