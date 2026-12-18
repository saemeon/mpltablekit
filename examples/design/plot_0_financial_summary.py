"""
Financial summary
=================

An income statement with subtotals and a result row. Numbers and their headers
are right-aligned (G1) with one decimal in every row, totals included (G3), a
thousand separator and a true minus sign (G5); the unit sits in the title, not
in the cells (G6). Three rules frame the header and the body (G7), a thin rule
and bold mark the subtotals and the result (G12), and a source line closes the
table (G14).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

index = pd.MultiIndex.from_tuples(
    [
        ("Revenue", "Products"),
        ("Revenue", "Services"),
        ("Revenue", "Licences"),
        ("Revenue", "Total revenue"),
        ("Costs", "Staff"),
        ("Costs", "Materials"),
        ("Costs", "Other"),
        ("Costs", "Total costs"),
        ("Operating result", None),
    ]
)
income = pd.DataFrame(
    {
        "2024": [1412.3, 688.0, 54.1, 2154.4, -1301.2, -442.7, -138.4, -1882.3, 272.1],
        "2025": [1455.8, 701.4, 49.6, 2206.8, -1322.9, -451.0, -141.2, -1915.1, 291.7],
    },
    index=index,
)
income["Change (%)"] = (income["2025"] / income["2024"] - 1) * 100


def amount(value):
    """Return the value with a thousand separator and a true minus sign."""
    return f"{value:,.1f}".replace("-", "\N{MINUS SIGN}")


def change(value):
    """Return the change with its sign, a plus or a true minus."""
    return f"{value:+.1f}".replace("-", "\N{MINUS SIGN}")


fig, ax = plt.subplots(figsize=(6, 4.4))
ax.axis("off")
t = mtl.table(
    income,
    ax=ax,
    header=mtl.booktabs,
    rows=mtl.title_rows,
    formats={"2024": amount, "2025": amount, "Change (%)": change},
    bbox=(0, 0, 1, 1),
    fontsize=11,
)
t.header[0, :].set(ha="right")

# Subtotals: a rule above the numbers only, as in accounts.
subtotals = [("Revenue", "Total revenue"), ("Costs", "Total costs")]
t.loc[subtotals, :].rule("above", linewidth=0.6, color="0.4")
t.rows[subtotals].set(fontweight="bold")

# The result: bold, with a rule across the whole row.
t.rows[[("Operating result", None)]].set(fontweight="bold").rule("above")

t.add_note(
    "Income statement, 2024 and 2025 (EUR thousand)",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note("Source: made-up accounts of a small firm.")

_ = plt.tight_layout()
