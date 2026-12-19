"""
A verb of your own
==================

A verb is a function that takes a selection, draws base layers on its parts and
returns the selection. This one, ``circle``, has the three things the built-in
verbs have: a ``per=`` parameter, properties that can be functions of the
values, and a drawing-order band.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Ellipse

import mpltablelayers as mtl


def circle(sel, *, per="cell", zorder=mtl.OUTLINE_ZORDER, **props):
    """Draw an ellipse around each part of the selection."""
    layers = []
    for part in sel.split(per):
        # a property that is a function gets the values of the part
        values = part.values
        given = {k: v(values) if callable(v) else v for k, v in props.items()}
        given.setdefault("fill", False)
        ellipse = Ellipse((0.5, 0.5), 0.95, 0.9)
        layers.append(mtl.PatchLayer(part, ellipse, zorder=zorder, **given))
    mtl.LayerGroup(sel, layers, label="circle")
    return sel


scores = pd.DataFrame(
    {
        "Maths": [72, 91, 44, 65, 88],
        "Physics": [68, 95, 39, 71, 82],
        "Biology": [80, 77, 58, 93, 92],
        "History": [61, 84, 70, 55, 90],
    },
    index=["Ada", "Ben", "Cleo", "Dan", "Eva"],
)

# %%
# One ellipse per cell, coloured by the value
# -------------------------------------------
# ``per="cell"`` splits the selection into single cells. ``edgecolor`` is a
# function: it gets the values of each part (here a list of one value), so
# marks below 50 are red and marks of 90 and more are green. The verb returns
# the selection, so a built-in verb chains on it. The numbers are centred, so
# each ellipse sits round its number.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(scores, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, header=mtl.booktabs)
t.loc[:, :].set(ha="center")
t.header[0, :].set(ha="center")

extremes = t.loc[:, :].where(lambda d: (d < 50) | (d >= 90))
circle(
    extremes,
    edgecolor=lambda values: "#c0504d" if values[0] < 50 else "#3f8a52",
    linewidth=1.6,
).bold()

_ = plt.tight_layout()

# %%
# One ellipse per block, behind the text
# --------------------------------------
# ``per="block"`` draws one ellipse around each block of adjacent cells: here
# the two pairs of top marks. With ``zorder=mtl.FILL_ZORDER`` and a face
# colour, the ellipse lies under the cell texts and the cell edges, as
# ``shade`` does. ``t.layers["circle"]``
# holds one group per call; ``t.layers["circle"][-1].remove()`` would take the
# last call away.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(scores, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, header=mtl.booktabs)
t.loc[:, :].set(ha="center")
t.header[0, :].set(ha="center")

circle(
    t.loc["Ben", ["Maths", "Physics"]] | t.loc["Eva", ["Biology", "History"]],
    per="block",
    zorder=mtl.FILL_ZORDER,
    fill=True,
    facecolor="#fbe3b8",
    edgecolor="none",
)

_ = plt.tight_layout()
