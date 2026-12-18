"""
Key figures against target
==========================

Six key figures of a quarter, each against its target. Each row has its own
unit, so the unit goes with the row label (G6), and each row its own
precision (G4). The variance is one unit for all rows, the percentage of
target, with a sign and a true minus (G5), and a light bar beside it repeats
its size and sign (G10). The two figures that missed their target by more than 5 % are
the only bold rows, so the highlight does not rest on colour alone (G10). A
footnote states how the variance is signed (G14).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

kpis = pd.DataFrame(
    {
        "unit": ["EUR m", "%", "", "%", "%", "days"],
        "decimals": [1, 1, 0, 1, 1, 1],
        "Actual": [48.6, 37.2, 1310, 2.9, 91.5, 4.8],
        "Target": [50.0, 36.0, 1200, 2.5, 95.0, 4.0],
        "lower is better": [False, False, False, True, False, True],
    },
    index=[
        "Revenue",
        "Gross margin",
        "New customers",
        "Churn rate",
        "On-time delivery",
        "Time to resolve",
    ],
)
# Variance in % of target, signed so that a positive value is good.
better = (kpis["Actual"] - kpis["Target"]) / kpis["Target"] * 100
kpis["Variance\n(%)"] = better.where(~kpis["lower is better"], -better)


def amount(row, column):
    """Return a value with the row's own precision and a thousand separator."""
    return f"{row[column]:,.{row['decimals']}f}"


table = pd.DataFrame(
    {
        "Actual": [amount(row, "Actual") for _, row in kpis.iterrows()],
        "Target": [amount(row, "Target") for _, row in kpis.iterrows()],
        "Variance\n(%)": kpis["Variance\n(%)"].to_numpy(),
    },
    index=[
        f"{name} ({unit})" if unit else name
        for name, unit in zip(kpis.index, kpis["unit"], strict=True)
    ],
)
# A second column of the variance holds the bars, without text.
table["Bar"] = table["Variance\n(%)"]
missed = table.index[kpis["Variance\n(%)"].to_numpy() < -5]


def variance(value):
    """Return the variance with its sign, a plus or a true minus."""
    return f"{value:+.1f}".replace("-", "\N{MINUS SIGN}")


fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(
    table,
    ax=ax,
    header=mtl.booktabs,
    formats={"Variance\n(%)": variance, "Bar": ""},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
t.header[0, :].set(ha="right", va="bottom")
t.header[0, ["Bar"]].set(text="")

# Light bars on one scale around zero: blue for better, red for worse.
t.loc[:, ["Bar"]].set(width=6).data_bars(
    vmin=-25, vmax=25, color="#c9d9ec", negative_color="#f0cfce", zero_line=True
)
t.rows[missed].set(fontweight="bold")
t.header[0, ["Variance\n(%)"]].add_footnote(
    "Variance: actual against target, in % of target. Positive is better,\n"
    "also where a lower value is better."
)

t.add_note(
    "Key figures, third quarter 2025",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note("Bold: more than 5 % worse than target. Source: made-up figures.")

_ = plt.tight_layout()
