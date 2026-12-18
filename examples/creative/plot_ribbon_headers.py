"""
Ribbon and tab headers
======================

Header selections take any shape. Two verbs of your own draw them: ``ribbon``
puts a banner with folded ends over the top header level, and
``tabs`` turns each cell of the level below into a folder tab. An ``ImageLayer``
fades the points column from white to blue.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.patches import Polygon

import mpltablelayers as mtl

teams = ["Otters", "Herons", "Badgers", "Lynxes", "Ravens", "Foxes"]
columns = pd.MultiIndex.from_tuples(
    [("Home", "W"), ("Home", "L"), ("Away", "W"), ("Away", "L"), ("Season", "Pts")]
)
league = pd.DataFrame(
    [
        [7, 1, 5, 3, 36],
        [6, 2, 5, 3, 33],
        [6, 2, 3, 5, 27],
        [4, 4, 4, 4, 24],
        [3, 5, 3, 5, 18],
        [2, 6, 1, 7, 9],
    ],
    index=teams,
    columns=columns,
)

# %%
# Two verbs of your own
# ---------------------
# Both draw polygons in selection coordinates through ``PatchLayer``. The ribbon
# reaches past its cells with ``pad``; its folded ends are a second, darker
# ``PatchLayer`` behind it. ``LayerGroup`` keeps the parts of each ribbon under the
# verb's label and names them by their role.


def ribbon(selection, color="#4a7ab5", *, pad=(6, -2), **props):
    """Draw a banner with folded ends over each block of a selection."""
    dark = tuple(0.6 * c for c in to_rgb(color))
    groups = []
    for part in selection.split("block"):
        band = Polygon(
            [(0, 0), (1, 0), (1, 1), (0, 1)], facecolor=color, linewidth=0, **props
        )
        ends = [
            Polygon(
                [
                    (-0.06, -0.25),
                    (0.02, -0.25),
                    (0.02, 0.75),
                    (-0.06, 0.75),
                    (-0.03, 0.25),
                ]
            ),
            Polygon(
                [(0.98, -0.25), (1.06, -0.25), (1.03, 0.25), (1.06, 0.75), (0.98, 0.75)]
            ),
        ]
        band_layer = mtl.PatchLayer(part, band, pad=pad)
        band_layer.set_label("band")
        end_layers = []
        for end in ends:
            layer = mtl.PatchLayer(
                part, end, pad=pad, facecolor=dark, linewidth=0, zorder=0.9
            )
            layer.set_label("end")
            end_layers.append(layer)
        groups.append(mtl.LayerGroup(part, [*end_layers, band_layer], label="part"))
    mtl.LayerGroup(selection, groups, label="ribbon")
    return selection


def tabs(selection, color="#e3eef8", *, slant=0.12, **props):
    """Draw a folder tab on each cell of a selection."""
    props.setdefault("edgecolor", "#4a7ab5")
    props.setdefault("linewidth", 0.8)
    layers = []
    for cell in selection.split("cell"):
        shape = Polygon(
            [(0.04, 0), (0.04 + slant, 0.85), (0.96 - slant, 0.85), (0.96, 0)],
            closed=False,
            facecolor=color,
            **props,
        )
        layers.append(mtl.PatchLayer(cell, shape))
    mtl.LayerGroup(selection, layers, label="tabs")
    return selection


# %%
# A league table with ribbons and tabs
# ------------------------------------

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    league, ax=ax, bbox=(0.03, 0, 0.94, 0.9), header=mtl.HeaderStyle(), fontsize=11
)
t.header[:].set(height=1.3)

ribbon(t.header[0, :]).set(color="white", fontweight="bold")
# white lines between the groups of the banner
for group in ["Away", "Season"]:
    t.header[0, group].rule("left", color="white", linewidth=2)
tabs(t.header[1, :]).set(color="#4a7ab5", fontweight="bold")

# The points column fades from white at the top to blue at the bottom.
fade = np.linspace(0, 1, 64)[:, None, None] * (1 - np.array(to_rgb("#c9dcef")))
mtl.ImageLayer(t.loc[:, ("Season", "Pts")], 1 - fade, aspect="auto")
t.loc[:, ("Season", "Pts")].set(fontweight="bold")
t.rows[:].rule("above", color="#4a7ab5", linewidth=1.2)
ax.set_title("Spring league after 16 rounds", loc="left", fontsize=12)

_ = plt.tight_layout()
