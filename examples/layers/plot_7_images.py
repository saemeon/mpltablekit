"""
Images in cells
===============

``images`` draws an image in each cell, chosen by the cell's value, e.g. a badge
or a flag per team. ``ImageLayer`` draws one image on the box of any selection.
Each image keeps its aspect ratio, centred in the box, and follows the cells.
"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb

import mpltablelayers as mtl


def stripes(*colors, horizontal=False):
    """Return a flag-like image, 9 by 6 pixels: one band per colour."""
    rgb = np.array([to_rgb(c) for c in colors])
    if horizontal:
        rows = np.repeat(rgb, 6 // len(colors), axis=0)
        return np.broadcast_to(rows[:, None, :], (6, 9, 3))
    cols = np.repeat(rgb, 9 // len(colors), axis=0)
    return np.broadcast_to(cols[None, :, :], (6, 9, 3))


badges = {
    "ROV": stripes("#4a7ab5", "#e3eef8", "#4a7ab5"),
    "ALB": stripes("#c0504d", "#e3eef8", horizontal=True),
    "HAR": stripes("#2f5f8a", "#a9c0dd", "#2f5f8a", horizontal=True),
    "UTD": stripes("#c0504d", "#f2c14e", "#c0504d"),
    "ATH": stripes("0.2", "#e3eef8", horizontal=True),
    "WAN": stripes("#f2c14e", "#4a7ab5", "#f2c14e"),
}

league = pd.DataFrame(
    {
        "Badge": ["ROV", "ALB", "HAR", "UTD", "ATH", "WAN"],
        "Played": [16, 16, 16, 15, 16, 15],
        "Points": [41, 37, 33, 30, 26, 21],
        "Goal diff": [18, 11, 6, 0, -4, -12],
    },
    index=["Rovers", "Albion", "Harbour", "United", "Athletic", "Wanderers"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
# an empty format leaves the code out, so only the badge shows
t = mtl.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, formats={"Badge": ""})
_ = t.loc[:, "Badge"].images(badges, pad=-4, interpolation="nearest")
_ = t.loc[:, "Points"].shade(facecolor="#e3eef8")

_ = plt.tight_layout()

# %%
# One image on a selection
# ------------------------
# ``ImageLayer`` places one image on the box of a selection, as ``PatchLayer``
# places a patch. With ``aspect="auto"`` the image fills the box; a negative
# ``pad`` keeps it off the cell edges. Without a ``zorder`` an image sits above
# the cell fills and below the cell edges and texts, so a text over it stays
# readable.

rng = np.random.default_rng(7)
weather = pd.DataFrame(
    rng.normal(18, 4, size=(5, 4)).round(1),
    index=["Harbourside", "Hillcrest", "Lakeview", "Riverside", "Old Town"],
    columns=["Mon", "Tue", "Wed", "Thu"],
)

# a logo made in code: a blue disc on a transparent background
yy, xx = np.mgrid[-1:1:64j, -1:1:64j]
logo = np.zeros((64, 64, 4))
logo[..., :3] = to_rgb("#4a7ab5")
logo[..., 3] = (xx**2 + yy**2 <= 0.8).astype(float)

# a horizontal gradient from the accent blue to white
gradient = np.linspace(0, 1, 64)[None, :, None]
blue = np.array(to_rgb("#a9c0dd"))
band = blue + (1 - blue) * gradient

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
u = mtl.table(weather, ax=ax, bbox=(0, 0, 1, 1), fontsize=11)
_ = mtl.ImageLayer(u.cells[0, 0], logo, pad=-3)
_ = mtl.ImageLayer(u.loc["Lakeview", :], band, aspect="auto", pad=(0, -2))

_ = plt.tight_layout()
