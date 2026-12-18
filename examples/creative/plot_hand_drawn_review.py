"""
Hand-drawn review marks
=======================

Matplotlib's sketch style makes any layer look drawn by hand: layers are plain
artists, so the ``path.sketch`` setting applies to the ones made inside
``plt.rc_context``. A verb of your own, ``scribble``, draws a wobbly double loop
around each block of a selection.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(3)
shops = ["Harbour", "Old Town", "Station", "Market", "Riverside", "Airport"]
sales = pd.DataFrame(
    rng.integers(40, 95, size=(6, 4)),
    index=shops,
    columns=["Q1", "Q2", "Q3", "Q4"],
)
sales.loc["Station", "Q4"] = 18
sales.loc["Riverside", ["Q3", "Q4"]] = [131, 138]

# %%
# A verb of your own
# ------------------
# ``scribble`` draws one ``PathLayer`` per block of the selection: a loop that goes
# round twice, with a radius that wobbles a little. The points are in selection
# coordinates, so the loop follows the cells; ``pad`` grows the box in points. A
# group of several loops goes into one ``LayerGroup`` under the verb's name.


def scribble(selection, *, per="block", pad=(0, 4), rng=None, **props):
    """Circle each block of a selection with a wobbly loop drawn twice."""
    rng = np.random.default_rng(rng)
    props.setdefault("color", "#c0504d")
    props.setdefault("linewidth", 1.4)
    props.setdefault("zorder", mtl.OUTLINE_ZORDER)
    layers = []
    for part in selection.split(per):
        turn = np.linspace(0, 2.15 * 2 * np.pi, 200)
        radius = 0.5 + 0.04 * np.sin(turn * 1.5 + rng.uniform(0, 6)) + turn * 0.004
        start = rng.uniform(0, 2 * np.pi)
        x = 0.5 + radius * np.cos(turn + start)
        y = 0.5 + radius * np.sin(turn + start)
        layers.append(mtl.PathLayer(part, list(zip(x, y)), pad=pad, **props))
    if len(layers) > 1:
        mtl.LayerGroup(selection, layers, label="scribble")
    else:
        layers[0].set_label("scribble")
    return selection


# %%
# Review marks in the sketch style
# --------------------------------
# Everything a verb makes inside ``rc_context`` takes the sketch style: a wobbly loop
# around the best two quarters, a box around the worst, a rule under the header and
# the arrows of the notes.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    sales, ax=ax, bbox=(0.02, 0.04, 0.78, 0.86), edges="horizontal", fontsize=11
)
ax.set_title("Units sold per shop, with a reviewer's marks", loc="left", fontsize=12)

red = "#c0504d"
note = {
    "xy": (1, 0.5),
    "textcoords": "offset points",
    "va": "center",
    "color": red,
    "fontstyle": "italic",
    "fontsize": 11,
    "arrowprops": {"arrowstyle": "->", "color": red},
}
with plt.rc_context({"path.sketch": (1.5, 40, 2)}):
    scribble(t.loc["Riverside", ["Q3", "Q4"]], rng=1)
    t.loc["Station", "Q4"].outline(pad=3, edgecolor=red, linewidth=1.5)
    t.header[0].rule("below", color=red, linewidth=1.5)
    t.loc["Riverside", "Q4"].annotate("new record!", xytext=(26, -14), **note)
    t.loc["Station", "Q4"].annotate("check this", xytext=(26, 8), **note)

_ = plt.tight_layout()
