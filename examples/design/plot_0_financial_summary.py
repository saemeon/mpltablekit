"""
Financial summary
=================

An income statement with subtotals and a result row. The row index is plain:
``insert_title_row`` adds the group titles. Numbers and their headers
are right-aligned (G1) with one decimal in every row, totals included (G3), a
thousand separator and a true minus sign (G5); the unit sits in the title, not
in the cells (G6). Three rules frame the header and the body (G7), a thin rule
and bold mark the subtotals and the result (G12), and a source line closes the
table (G14).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablekit as mtk

income = pd.DataFrame(
    {
        "2024": [1412.3, 688.0, 54.1, 2154.4, -1301.2, -442.7, -138.4, -1882.3, 272.1],
        "2025": [1455.8, 701.4, 49.6, 2206.8, -1322.9, -451.0, -141.2, -1915.1, 291.7],
    },
    index=[
        "Products",
        "Services",
        "Licences",
        "Total revenue",
        "Staff",
        "Materials",
        "Other",
        "Total costs",
        "Operating result",
    ],
)
income["Change (%)"] = (income["2025"] / income["2024"] - 1) * 100


amount = mtk.fmt_number(1)
change = mtk.fmt_number(1, sign=True)

fig, ax = plt.subplots(figsize=(6, 4.4))
ax.axis("off")
t = mtk.table(
    income,
    ax=ax,
    header=mtk.booktabs,
    rows=mtk.title_rows,
    formats={
        "2024": amount,
        "2025": amount,
        "Change (%)": mtk.fmt_number(1, sign=True),
    },
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
# The row structure comes first: a title row above the first row of each group.
t.rows["Products"].insert_title_row("Revenue")
t.rows["Staff"].insert_title_row("Costs")

t.header[0, :].set(ha="right")

# Subtotals are rows of the data: mpltablekit computes no values, it only
# styles the rows you give it. A rule above the numbers only, as in accounts.
subtotals = ["Total revenue", "Total costs"]
t.loc[subtotals, :].rule("above", linewidth=0.6, color="0.4")
t.rows[subtotals].bold()

# The result: bold, with a rule across the whole row.
t.rows["Operating result"].bold().rule("above")

t.frame.set_title("Income statement, 2024 and 2025")
t.frame.set_subtitle("EUR thousand")
t.frame.set_source("Source: made-up accounts of a small firm.")

_ = plt.tight_layout()
