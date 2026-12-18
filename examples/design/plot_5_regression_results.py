"""
Regression results
==================

Estimates of three models, each with its standard error in parentheses below
it. All estimates have three decimals (G3) and line up on the decimal point
(G5); a spanning header names the outcome over the model columns (G9). Rules
frame the header and the body and set the fit statistics apart (G7), and a
note defines the stars and the source (G14). A term left out of a model shows
a dash, not a blank (G15).
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

terms = ["Training hours", "Team size", "Remote share", "Constant"]
estimates = pd.DataFrame(
    {
        "(1)": [0.412, 0.087, None, 1.350],
        "(2)": [0.385, 0.091, -0.120, 1.120],
        "(3)": [0.301, 0.064, -0.143, 0.980],
    },
    index=terms,
)
errors = pd.DataFrame(
    {
        "(1)": [0.051, 0.032, None, 0.210],
        "(2)": [0.049, 0.031, 0.045, 0.200],
        "(3)": [0.058, 0.035, 0.047, 0.220],
    },
    index=terms,
)
fit = pd.DataFrame(
    {"(1)": ["1,204", "0.21"], "(2)": ["1,204", "0.26"], "(3)": ["1,198", "0.31"]},
    index=["Observations", "R²"],
)


def stars(estimate, error):
    """Return the stars of a two-sided test of a zero coefficient."""
    z = abs(estimate / error)
    return "***" if z > 3.29 else "**" if z > 2.58 else "*" if z > 1.96 else ""


# Each term takes two rows: the estimate, then its standard error. A right-
# aligned column lines up on the decimal point only if every text has the same
# width after its last digit. Thin and hair spaces fill in for a closing
# parenthesis and for missing stars; their widths match the glyphs of the
# default font, DejaVu Sans.
PAREN = "\N{THIN SPACE}\N{HAIR SPACE}\N{HAIR SPACE}"  # as wide as ")"
STAR = "\N{THIN SPACE}\N{THIN SPACE}\N{HAIR SPACE}"  # as wide as "*"

rows = {}
for term in terms:
    est_row, se_row = [], []
    for model in estimates:
        est, se = estimates.at[term, model], errors.at[term, model]
        if pd.isna(est):
            est_row.append("\N{EN DASH}" + PAREN + 3 * STAR)
            se_row.append("")
            continue
        mark = stars(est, se)
        est_text = f"{est:.3f}".replace("-", "\N{MINUS SIGN}")
        est_row.append(est_text + mark + (3 - len(mark)) * STAR + PAREN)
        se_row.append(f"({se:.3f})" + 3 * STAR)
    rows[(term, "estimate")] = est_row
    rows[(term, "error")] = se_row
for name, values in fit.iterrows():
    rows[(name, "fit")] = [v + PAREN + 3 * STAR for v in values]

table = pd.DataFrame.from_dict(rows, orient="index", columns=estimates.columns)
# The term names show once, on the estimate row.
table.index = [
    term if kind != "error" else f" {i}" for i, (term, kind) in enumerate(table.index)
]
# The model numbers end where the numbers end.
table.columns = pd.MultiIndex.from_product(
    [["Output per hour (log)"], [f"{model}{3 * STAR}" for model in table.columns]]
)

fig, ax = plt.subplots(figsize=(6, 4.4))
ax.axis("off")
t = mtl.table(table, ax=ax, header=mtl.booktabs, bbox=(0, 0, 1, 1), fontsize=11)
t.labels[:].set(ha="left")
t.header[1, :].set(ha="right")
# The standard-error rows hold no label.
t.labels[[name for name in table.index if name.startswith(" ")]].set(text="")
t.rows[["Observations"]].rule("above", linewidth=0.6)

t.add_note(
    "Training and output per hour: linear models",
    side="above",
    loc="left",
    fontsize=12,
    fontweight="bold",
)
t.add_note(
    "Standard errors in parentheses. * p < 0.05, ** p < 0.01, *** p < 0.001.\n"
    "Source: made-up panel of firms."
)

_ = plt.tight_layout()
