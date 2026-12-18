"""
Project status report
=====================

The projects of a programme, sorted by due date (G13). Text columns are
left-aligned and number columns right-aligned with their headers (G1, G2). The
budget column states its unit in the header (G6), and a light bar shows the
share of the budget spent beside its number. The status is a word and a
symbol; colour only repeats it (G10). The one late project is the only bold
row. Rules frame the header and the body; there is no grid (G7).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

projects = pd.DataFrame(
    {
        "Lead": ["Finance", "IT", "Operations", "Sales", "IT", "HR"],
        "Budget\n(EUR k)": [120, 450, 310, 85, 260, 60],
        "Spent\n(%)": [96, 71, 88, 40, 35, 12],
        "Status": ["Done", "Late", "At risk", "On track", "On track", "On track"],
        "Due": ["15 Jan", "28 Feb", "31 Mar", "30 Apr", "30 Jun", "30 Sep"],
    },
    index=[
        "Ledger upgrade",
        "Server move",
        "Store layout",
        "Partner portal",
        "Mail migration",
        "Hiring process",
    ],
)

symbols = {"Done": "✓", "On track": "●", "At risk": "▲", "Late": "■"}
colors = {"Done": "0.45", "On track": "0.45", "At risk": "#4a7ab5", "Late": "#c0504d"}

fig, ax = plt.subplots(figsize=(6.6, 4.4))
ax.axis("off")
t = mtl.table(
    projects,
    ax=ax,
    header=mtl.booktabs,
    formats={
        "Budget\n(EUR k)": "{:,}",
        "Spent\n(%)": "{:d}",
        "Status": lambda s: f"{symbols[s]}  {s}",
    },
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
text_columns = ["Lead", "Status"]
t.loc[:, text_columns].set(ha="left")
t.header[0, text_columns].set(ha="left")
# Other columns share the free width equally; the text columns get their own
# width (in em), so they do not overflow.
t.loc[:, text_columns].set(width=7.5)
t.header[0, ["Budget\n(EUR k)", "Spent\n(%)", "Due"]].set(ha="right")
t.header[0, :].set(va="bottom")

# Spent: a light bar under the number, on one scale from 0 to 100 %.
t.loc[:, ["Spent\n(%)"]].data_bars(vmin=0, vmax=100, color="#e3eef8")

# Status colour repeats the word and the symbol.
for status, color in colors.items():
    t.loc[projects["Status"] == status, ["Status"]].set(color=color)
t.rows[["Server move"]].set(fontweight="bold")

t.add_note(
    "Programme status, end of February",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note("Spent: share of the budget used so far. Source: made-up programme.")

_ = plt.tight_layout()
