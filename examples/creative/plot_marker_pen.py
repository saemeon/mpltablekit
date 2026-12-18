"""
Marker pen on a timetable
=========================

A verb of your own, ``marker``, strokes the cells like a highlighter pen: one
slightly tilted band with ragged ends per block, as a ``PatchLayer`` with a
``Polygon``. It returns the selection, so it chains with the built-in verbs, and
``add_connection`` draws a looping arrow from one marked cell to the next. A
second figure chains the verbs and restyles their layers afterwards.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon

import mpltablelayers as mtl

stops = ["Main Square", "Library", "Old Mill", "Hospital", "Lakeside", "Zoo"]
minutes = np.array([0, 4, 9, 13, 18, 24])
first = [7 * 60 + 5, 7 * 60 + 35, 8 * 60 + 5, 8 * 60 + 35, 9 * 60 + 5]
timetable = pd.DataFrame(
    [[f"{(f + m) // 60:02d}:{(f + m) % 60:02d}" for f in first] for m in minutes],
    index=stops,
    columns=[f"Bus {n}" for n in range(1, 6)],
)

# %%
# A verb of your own
# ------------------
# The band is a polygon in selection coordinates, (0, 0) to (1, 1) on the cells of
# each block, so it stretches with them. ``selection.split(per)`` gives the blocks;
# the verb labels its layer, or a ``LayerGroup`` of several, with its own name.


def marker(selection, color="#f7e463", *, per="block", rng=None, **props):
    """Stroke each block of a selection with a highlighter band."""
    rng = np.random.default_rng(rng)
    props.setdefault("alpha", 0.6)
    props.setdefault("linewidth", 0)
    layers = []
    for part in selection.split(per):
        tilt = rng.uniform(-0.06, 0.06)
        ends = rng.uniform(-0.03, 0.03, size=4)
        band = Polygon(
            [
                (-0.02 + ends[0], 0.12 - tilt),
                (1.02 + ends[1], 0.12 + tilt),
                (1.04 + ends[2], 0.5 + tilt),
                (1.02 + ends[3], 0.88 + tilt),
                (-0.02 + ends[0], 0.88 - tilt),
                (-0.04 + ends[1], 0.5 - tilt),
            ],
            facecolor=color,
        )
        layers.append(mtl.PatchLayer(part, band, **props))
    if len(layers) > 1:
        mtl.LayerGroup(selection, layers, label="marker")
    else:
        layers[0].set_label("marker")
    return selection


# %%
# Planning a trip
# ---------------
# Yellow marks the stops and the buses taken, green the change from bus 2 to bus 3.
# ``add_connection`` links one marked selection to the next, as the trip goes.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(timetable, ax=ax, bbox=(0, 0, 1, 0.9), edges="horizontal", fontsize=11)
t.cells[:, :].set(edgecolor="0.8")
t.header[0].set(fontweight="bold")
ax.set_title("Line 7, weekday mornings", loc="left", fontsize=12)

get_on = t.loc["Main Square", "Bus 2"]
change = t.loc["Hospital", ["Bus 2", "Bus 3"]]
get_off = t.loc["Zoo", "Bus 3"]

marker(t.labels[["Main Square", "Zoo"]], per="cell", rng=1)
marker(get_on, rng=2)
marker(get_off, rng=3)
marker(t.labels["Hospital"] | change, "#9fd8a4", rng=4)
mtl.add_connection(
    get_on,
    change,
    xy=(0.5, 0.15),
    to_xy=(0.2, 0.9),
    arrowstyle="->",
    connectionstyle="arc3,rad=0.5",
    color="0.3",
    linewidth=1,
)
mtl.add_connection(
    change,
    get_off,
    xy=(0.58, 0.15),
    to_xy=(0.12, 0.9),
    arrowstyle="->",
    connectionstyle="arc3,rad=0.2",
    color="0.3",
    linewidth=1,
)

_ = plt.tight_layout()

# %%
# Chain, then restyle
# -------------------
# ``marker`` returns its selection, as every built-in verb does, so it chains with
# ``outline`` and ``annotate``. The layers stay reachable afterwards:
# ``selection.layers`` holds the layers on these cells, and a label picks one to
# restyle with ``set``.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(timetable, ax=ax, bbox=(0, 0, 0.78, 0.9), edges="horizontal", fontsize=11)
t.cells[:, :].set(edgecolor="0.8")
t.header[0].set(fontweight="bold")
ax.set_title("Late buses from the Library", loc="left", fontsize=12)

late = t.loc["Library", ["Bus 4", "Bus 5"]]
marker(late, rng=5).outline("round", pad=2, edgecolor="0.3").annotate(
    "after class",
    xy=(1, 0.5),
    xytext=(14, 0),
    textcoords="offset points",
    va="center",
    fontsize=11,
    arrowprops={"arrowstyle": "->", "color": "0.3"},
)

# Restyle afterwards: a pink marker and a dashed outline.
late.layers["marker"].set(facecolor="#f4a6bd")
late.layers["outline"].set(linestyle="--")

_ = plt.tight_layout()
