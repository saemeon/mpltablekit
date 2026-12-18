"""
Survey results
==============

Staff survey answers by statement, two years side by side. A spanning header
groups the years of each answer (G9), the unit stays in the group header (G6),
and percentages have no decimals, as the samples do not support more (G4).
Numbers and their headers are right-aligned, the statements left-aligned (G1,
G2). Rows are sorted by this year's agreement (G13). A footnote defines a term
and a source line closes the table (G14).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

columns = pd.MultiIndex.from_tuples(
    [
        ("Agree (%)", "2024"),
        ("Agree (%)", "2025"),
        ("Disagree (%)", "2024"),
        ("Disagree (%)", "2025"),
        ("Answers", "2025"),
    ]
)
survey = pd.DataFrame(
    [
        [71, 74, 12, 11, 1210],
        [55, 58, 25, 22, 1201],
        [48, 53, 30, 27, 1198],
        [39, 45, 41, 33, 1187],
        [52, 44, 27, 35, 1204],
    ],
    index=[
        "Team works well",
        "Would recommend us",
        "Workload is fair",
        "Leaders inform well",
        "Pay is fair",
    ],
    columns=columns,
).sort_values(("Agree (%)", "2025"), ascending=False)

fig, ax = plt.subplots(figsize=(6.6, 4.4))
ax.axis("off")
t = mtl.table(
    survey,
    ax=ax,
    header=mtl.booktabs,
    formats={("Answers", "2025"): "{:,}"},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.labels[:].set(ha="left")
t.header[1, :].set(ha="right")

# The one statement whose agreement fell: bold, with the drop in the text.
t.loc[["Pay is fair"], [("Agree (%)", "2025")]].set(fontweight="bold")
t.loc[["Pay is fair"], [("Agree (%)", "2025")]].add_footnote(
    "Down 8 points: the only statement with less agreement than in 2024."
)
t.header[0, "Answers"].add_footnote("Answers: staff who rated the statement.")

t.add_note(
    "Staff survey: share who agree, by statement",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note("Source: made-up survey; the rest answered neither.")

_ = plt.tight_layout()
