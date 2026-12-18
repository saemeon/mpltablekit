"""
Matrices
========

Two matrices drawn as tables: a confusion matrix with ``heat``, ``outline`` and
``add_bracket``, and a correlation matrix whose cells hold circles drawn with
``map_cells``.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize
from matplotlib.patches import Circle

import mpltablelayers as mtl

# %%
# A confusion matrix
# ------------------
# ``heat`` colours each count, and ``add_bracket`` names the two axes of the
# matrix: the predicted class above the columns, the actual class beside the rows.
# ``outline`` marks the cells on the diagonal, the right answers. The counts are
# made up: a camera on a packing line sorts fruit into four kinds.

kinds = ["Apple", "Pear", "Plum", "Cherry"]
counts = pd.DataFrame(
    [[182, 11, 4, 3], [14, 160, 6, 0], [3, 5, 121, 21], [1, 0, 17, 152]],
    index=kinds,
    columns=kinds,
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    counts, ax=ax, bbox=(0.2, 0, 0.8, 0.86), fontsize=11, cellLoc="center",
    edges="open",
)  # fmt: skip
# a scale up to twice the largest count keeps the fills light under the numbers
t.loc[:, :].heat("Blues", norm=Normalize(0, 2 * counts.to_numpy().max()))
for kind in kinds:
    t.loc[kind, kind].outline(edgecolor="0.3", linewidth=1)

_ = t.header[0, :].add_bracket(
    "above", "Predicted", depth=6, textprops={"fontweight": "bold"}
)
_ = t.loc[:, kinds[0]].add_bracket(
    "left", "Actual", outside=True, depth=6, textprops={"fontweight": "bold"}
)

_ = plt.tight_layout()

# %%
# A correlation matrix with circles
# ---------------------------------
# ``map_cells`` draws a ``Circle`` in each cell, its area by the size of the
# correlation and its colour by the sign. The numbers stay readable above the
# circles. The made-up readings of soil samples come from a seeded random
# generator.

rng = np.random.default_rng(3)
n = 60
moisture = rng.normal(30, 6, n)
nitrogen = rng.normal(20, 4, n)
readings = pd.DataFrame(
    {
        "Moisture": moisture,
        "Nitrogen": nitrogen,
        "pH": 7.4 - 0.04 * nitrogen + rng.normal(0, 0.15, n),
        "Temp": 24 - 0.3 * moisture + rng.normal(0, 1.5, n),
        "Light": 70 - 0.9 * moisture + rng.normal(0, 6, n),
        "Yield": 0.6 * moisture + 0.9 * nitrogen + rng.normal(0, 4, n),
    }
)
corr = readings.corr()

fig, ax_corr = plt.subplots(figsize=(6, 4.2))
ax_corr.axis("off")
t_corr = mtl.table(
    corr,
    ax=ax_corr,
    bbox=(0, 0, 1, 1),
    fontsize=11,
    cellLoc="center",
    edges="open",
    formats=dict.fromkeys(corr, "{:.2f}"),
)
t_corr.header[0].rule("below")


# One circle per cell. ``square=True`` makes the box the square around the cell,
# so the circle stays round; a radius of 0.3 keeps the largest circle inside the
# cell, which is wider than high.
def circle(selection, value, facecolor):
    patch = Circle((0.5, 0.5), 0.3 * np.sqrt(value))
    return mtl.PatchLayer(
        selection, patch, square=True, facecolor=facecolor, alpha=0.45
    )


def sign_color(value):
    return "#4a7ab5" if value > 0 else "#c0504d"


mtl.map_cells(circle, t_corr.loc[:, :], value=abs, facecolor=sign_color)

_ = plt.tight_layout()
