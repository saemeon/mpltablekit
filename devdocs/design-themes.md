# Design: table themes

Status: built (2026-12-18). Roadmap item "Report theme" under "From DataFrame to polished table".

## Goal

One short path from a plain DataFrame to a finished table: `mtl.table(df, theme="report")`. The design gallery (`examples/design/`) repeats the same five to eight lines in every table: booktabs rules, a format per number column, `ha="left"` on the labels and text columns, `ha="right"` on the number headers, the index name written into the corner cell. A theme does this once.

## What a theme is

A theme is a named bundle of defaults that `table()` applies while it builds the table. It is the first concrete form of the "style sheets" idea in ROADMAP.md (a named set of defaults, as matplotlib's style sheets). It decides only what the data itself tells: the dtype of each column and of the index, and the index names. It does not add a title, a source, colours or layers that depend on the message; those stay with `t.frame` and the verbs (owner: title and source are not `table` arguments).

Relation to what exists:
- `header=` (`HeaderStyle`, presets `booktabs`, `plain`, ...) and `rows=` (`RowStyle`, presets) describe one part of the table. A theme names a header style and may name a row style; it does not replace these objects.
- A later user-defined theme or style sheet is the same object with other values. The object is private (`_themes.Theme`), and `theme=` takes a registered name. Decision (coordinator, 2026-12-18): no public `Theme` and no `register_theme` until a second theme exists; it stays a roadmap idea.
- Layers as theme defaults (zebra stripes, rules above totals) wait for the content-layers work: a theme that adds layers is a later step.

## What `theme="report"` sets

| Part | Value | Rule |
|---|---|---|
| Rules | header style `booktabs`: top, middle and bottom rule; trimmed span rules; no vertical lines | G7 |
| Integer columns | `fmt_number(0)`: thousand separator, true minus | G5 |
| Float columns | `fmt_number(d)`, one `d` per column, see below | G3, G4, G5 |
| Missing values | `na_rep="–"` (en dash; `na_rep="[x]"` for the Analysis Function's symbol) | G15 |
| Body alignment | numbers (int, float, not bool) right; everything else left | G1, G2 |
| Header alignment | a header cell over one column aligns like that column; a span over several columns stays centred over its rule | G1 |
| Label columns | aligned like the index: a numeric index right, else left | G1, G2 |
| Corner cell | the index name, in the bottom header row, aligned like the label column | — |

Decimals of a float column: the fewest decimals, 0 to 2, that show every value exactly (1412.3 → 1; 5.25 → 2; 3.0 → 0). If no such number exists (computed values such as 291.7 / 272.1), three significant digits of the median absolute value, clamped to 0 to 2 (median 230 → 0; median 3.07 → 2; median 0.31 → 2). Percent columns are not guessed: give `fmt_percent` in `formats=`.

Index name in the corner: in the bottom header row, label column `k` gets the name of index level `k` with the "columns" row style; with one label column, it gets the name of the innermost level (the level whose labels the body rows show). A level without a name leaves its corner cell empty.

## Theme-only or general: the corner cell

The index name in the corner is theme-only. Reason: the default output of `mtl.table` must stay unchanged (owner), and many frames carry an index name by accident (`groupby`, `set_index`, `pivot_table` set it), so drawing it by default would change existing tables and add text the user did not ask for. A table without a theme still gets the name with `t.cells[0, 0].set(text=...)`, as before.

## Precedence

An argument the user passes wins over the theme for everything that argument controls:
- `header=`: the user's header style, including its `align`; the theme then leaves the header alignment alone.
- `rows=`: the user's row style, including its label alignment; the theme then leaves the label alignment alone.
- `formats=`: the user's format for each column it names; the theme formats the other number columns.
- `na_rep=`: the user's text (the default changes from `""` to `None`, which means "" without a theme; the output without a theme is unchanged).
- `cellLoc=`: the user's body alignment; the theme then leaves the body alignment alone.
- A Styler as input: its formatted texts and its cell styles win, as they win over `table`'s defaults today (they are applied last).
- Everything set after `table()` returns (`set`, `bold`, layers) wins, since it comes later.

Unknown theme name: `ValueError` listing the known names.

## Known limits

- An integer column of years (2024) is formatted "2,024". Give `formats={"Year": "{}"}`, or make the column a string or the index.
- A column of mixed types (object dtype holding numbers) counts as text.
- Alignment and formats are decided once, at `table()`, from the dtypes then; they do not follow later changes of `t.data`.
