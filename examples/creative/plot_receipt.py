"""
A receipt with torn edges
=========================

A table can be printed on anything. A verb of your own, ``paper``, puts a sheet
with torn top and bottom edges under a selection, as a ``PatchLayer`` below the
cells; ``rule`` with a dashed ``linestyle`` and ``add_note`` do the rest.
"""

# %%
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon

import mpltablelayers as mtl

items = pd.DataFrame(
    {"Qty": [2, 1, 3, 1, 2], "Price": [2.40, 3.80, 1.20, 4.50, 2.90]},
    index=["Rye loaf", "Apple tart", "Pretzel", "Seed bread", "Cinnamon bun"],
)
items["Sum"] = items["Qty"] * items["Price"]
items.loc["TOTAL"] = [np.nan, np.nan, items["Sum"].sum()]

# %%
# A verb of your own
# ------------------
# The sheet is one polygon in selection coordinates: a zigzag along the top and
# the bottom edge. ``pad`` grows the box in points, so the sheet has a margin round
# the cells and the notes. ``FILL_ZORDER`` puts it under the cell fills, which are
# transparent here.


def paper(selection, color="white", *, teeth=28, depth=0.015, pad=(14, 48), **props):
    """Put a sheet of paper with torn top and bottom edges under a selection."""
    x = np.linspace(0, 1, 2 * teeth + 1)
    zig = depth * (np.arange(x.size) % 2)
    top = np.column_stack([x, 1 - zig])
    bottom = np.column_stack([x[::-1], zig])
    sheet = Polygon(np.vstack([bottom, top]), facecolor=color, linewidth=0)
    props.setdefault("zorder", mtl.FILL_ZORDER - 0.1)
    props.setdefault("path_effects", [pe.withSimplePatchShadow((2, -2), alpha=0.2)])
    layer = mtl.PatchLayer(selection, sheet, pad=pad, **props)
    layer.set_label("paper")
    return selection


# %%
# The receipt
# -----------

fig, ax = plt.subplots(figsize=(6, 4.2), facecolor="#d8d2c8")
ax.axis("off")
t = mtl.table(
    items,
    ax=ax,
    bbox=(0.2, 0.14, 0.6, 0.66),
    edges="open",
    fontsize=10,
    formats={"Qty": "{:.0f}", "Price": "{:.2f}", "Sum": "{:.2f}"},
)
t.cells[:, :].set(facecolor="none", family="monospace", color="0.15")
t.labels[:].set(ha="left")

dashes = {"color": "0.3", "linewidth": 1, "linestyle": (0, (3, 2))}
t.cells[0, :].rule("below", **dashes)
t.rows["TOTAL"].rule("above", **dashes).set(fontweight="bold")
t.rows["TOTAL"].rule("below", **dashes)

mono = {"family": "monospace", "color": "0.15"}
t.add_note(
    "THE LITTLE BAKERY\n12 Mill Lane",
    side="above",
    loc="center",
    pad=10,
    fontsize=11,
    fontweight="bold",
    **mono,
)
t.add_note(
    "Paid by card\nThank you, see you soon!", loc="center", pad=10, fontsize=9, **mono
)
paper(t.cells[:, :])

_ = plt.tight_layout()
