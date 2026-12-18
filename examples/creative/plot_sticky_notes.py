"""
Sticky notes on lab readings
============================

A verb of your own can combine built-in verbs. ``sticky_note`` calls ``annotate``
for a tilted yellow note with an arrow, adds a soft shadow with a path effect and
names the layer after itself, so ``t.layers["sticky_note"]`` finds every note.
"""

# %%
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import mpltablelayers as mtl

rng = np.random.default_rng(11)
readings = pd.DataFrame(
    rng.normal(4.0, 0.3, size=(6, 3)).round(2),
    index=[f"Sample {i}" for i in range(1, 7)],
    columns=["Run A", "Run B", "Run C"],
)
readings.loc["Sample 4", "Run C"] = 6.41

# %%
# A verb built from a verb
# ------------------------
# ``annotate`` returns the selection, so the verb takes the layer it just made from
# ``selection.layers``, the layers on these cells, as the last one labelled
# ``"annotate"``.


def sticky_note(selection, text, xytext=(40, 0), *, rotation=4, **props):
    """Stick a tilted note beside a selection, with an arrow to its cells."""
    props.setdefault("fontsize", 10)
    props.setdefault("color", "0.15")
    selection.annotate(
        text,
        xy=(1, 0.5),
        xytext=xytext,
        textcoords="offset points",
        rotation=rotation,
        ha="left",
        va="center",
        linespacing=1.4,
        bbox={"boxstyle": "square,pad=0.7", "facecolor": "#fff27a", "linewidth": 0},
        arrowprops={"arrowstyle": "->", "color": "0.35", "shrinkB": 4},
        **props,
    )
    layer = selection.layers["annotate"][-1]
    layer.set_label("sticky_note")
    shadow = pe.withSimplePatchShadow(offset=(2, -2), alpha=0.25)
    layer.artist.get_bbox_patch().set_path_effects([shadow])
    return selection


# %%
# Notes beside the readings
# -------------------------
# The notes ride on the cells: they move with the table when the figure is resized.

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    readings,
    ax=ax,
    bbox=(0, 0, 0.58, 0.9),
    edges="horizontal",
    fontsize=11,
    formats=dict.fromkeys(readings.columns, "{:.2f}"),
)
t.cells[:, :].set(edgecolor="0.8")
t.header[0].set(fontweight="bold")
ax.set_title("Nitrate in mg/L, three runs", loc="left", fontsize=12)

odd = t.loc["Sample 4", "Run C"]
odd.outline("ellipse", pad=(0, 3), edgecolor="#c0504d", linewidth=1.2)
sticky_note(odd, "Run C looks off.\nProbe was cold?\nRepeat on Monday.", (40, -30))
sticky_note(t.header[0, "Run C"], "Run C: new\nbatch of reagent", (30, 10), rotation=-3)

_ = plt.tight_layout()
