# Design: row structure

Status: decided and built (2026-12-19): model (a), verbs, with strategy S2; see [section 6](#6-owner-answers-2026-12-18-and-2026-12-19). Sections 1 to 5 are the proposal as written; they use the working names `insert_title` and `insert_space`, which became `insert_title_row` and `insert_empty_row`.

Question: how does a user give a table its row structure (labels, indent levels, parent rows, title rows, space rows, subtotals) without encoding it in the row index?

Short answer: split the structure in two. An indent is a property of a row: a verb can set it at any time. A title row or a space row is a new drawn row: it changes the grid. Insert such rows with verbs too, but only before the table is styled, and rebuild the table when they are inserted. The MultiIndex route stays as the automatic route. Details in [Recommendation](#4-recommendation).

## 1. What exists today

### One model, one input

`RowLayout` (`src/mpltablelayers/_select/rows.py`) is the model. It holds, per data row:

| Field | Meaning |
|---|---|
| `data` | the frame without its empty rows |
| `labels` | the drawn label, without indent |
| `levels` | indent steps |
| `parents` | whether the row is a parent (the nearest row with the labels of rows below it) |
| `title_rows` | `(data position, text)`: a title row above that data row |
| `empty_rows` | data positions with an empty row above; `len(data)` means below the last row |
| `empty_index` | the keys the empty rows had, so `t.rows["_chart"]` reaches them |

The only way to fill it is `RowLayout.from_frame(data)`, which reads the row index:

- A flat index: labels as given, level 0, no titles.
- A MultiIndex: each level is one indent step. The label of a row is its last level that is no filler (None, NaN, `""`).
- An outer label with a row of its own, e.g. `("North", None)`, is a parent: rows below it are indented one step.
- An outer label of the first level without a row of its own, e.g. `"Revenue"` in `("Revenue", "Products")`, is a title row above its rows. Its rows are not indented.
- A row without a drawn label and without values (`("_", None)`, `""`) is an empty row.
- A leading label that starts with `"_"` (`"_m/m"`) is not drawn. It only makes a key unique.

`RowStyle` decides how the layout is drawn. Its presets are public as `mtl.indented_rows` (mode `"indent"`), `mtl.title_rows` (mode `"titles"`: every first-level label is drawn as a title) and `mtl.label_columns` (one label column per level). The rename from `mtl.indent` / `mtl.titles` is already done, so the names `mtl.indent` and `mtl.insert_title` are free.

`TableSpec` turns the layout into drawn rows. Each drawn row is a `Track(region, pos)`: `BODY` with its data position, or `TITLE` / `EMPTY` with the data position it stands before. `t.loc` and `t.iloc` count data rows, so inserted rows do not shift them; `t.cells` counts drawn rows, so they do.

### Which examples use which form

| Form | Examples |
|---|---|
| MultiIndex with title levels (`title_rows`) | `design/plot_0_financial_summary`, `rows/plot_2_title_rows`, `tables/plot_1_formats`, `selections/plot_1_set`, README (`from_product`) |
| MultiIndex with `None` parents (`indented_rows`) | `rows/plot_0_row_styles`, `rows/plot_1_row_layout` |
| `("_", None)` or `"_chart"` empty rows | `rows/plot_1_row_layout`, `rows/plot_0_row_styles`, `selections/plot_0_selectors_and_keys`, `chart_links/plot_0_cell_centres` |
| `label_columns` (pivot look) | `selections/plot_2_conditions_and_levels`, `rows/plot_0_row_styles` |
| `indented_rows` on a simple index | `tables/plot_1`, `plot_2`, `headers/plot_0`, `plot_1` |

No example builds structure without the index.

### Where it hurts

1. **The structure is hidden in fillers.** In the income statement, the user writes `None` to say "this row has its own values and no title above it":

   ```python
   index = pd.MultiIndex.from_tuples([
       ("Revenue", "Products"), ..., ("Revenue", "Total revenue"),
       ("Costs", "Staff"), ..., ("Costs", "Total costs"),
       ("Operating result", None),   # why None? a first-level row of its own
   ])
   t = mtl.table(income, rows=mtl.title_rows, ...)
   t.rows[[("Revenue", "Total revenue"), ("Costs", "Total costs")]].bold()
   ```

   Whether `"Revenue"` is a title row or a parent row depends on whether a row `("Revenue", None)` exists somewhere else in the index. Every key the user selects later must be a full tuple.

2. **pandas operations break the layout.** A groupby with subtotals is the most common source of such a table, and the obvious code fails:

   ```python
   by_shop = sales.groupby(["region", "shop"])[["revenue"]].sum()
   by_region = sales.groupby("region")[["revenue"]].sum()
   by_region.index = pd.MultiIndex.from_arrays([by_region.index, [None] * len(by_region)])
   both = pd.concat([by_region, by_shop]).sort_index()
   mtl.table(both, rows=mtl.indented_rows)
   # ValueError: the row of ('North',) must stand above its row ('North', 'Bakery') ...
   ```

   `sort_index` puts `None` last (`na_position="last"`), so each total stands below its rows. The user must know `na_position="first"`. Other traps: a mask for `t.loc` has one value per row of `t.data`, not of the input frame, because empty rows are dropped (`devdocs/memory.md`); a repeated key needs a `"_"` marker.

3. **No way to change the structure after the frame is made.** To add a title above three rows of a flat frame, the user rebuilds the index as a MultiIndex.

What works well and must stay: a `groupby` on two keys draws as title rows with no extra code (`from_product` in the README), and the Styler route needs the keys as they are.

## 2. How others model it

Principles only. Marks: `[V]` checked against the page, `[U]` from memory, not checked.

- **great_tables (Python).** `GT(data, rowname_col=, groupname_col=)`: the stub labels come from one column, the row groups from another. `[V]` GT.html: groupname_col is "use as group labels for generation of row groups". Groups are ordered "in the order the values first appear" `[V]` (GT.tab_stub.html); `row_group_order` changes the order `[V]` (reference index). `tab_stub_indent(rows, indent="increase")` is a verb on a row selection: an int 0 to 5 sets the level, `"increase"`/`"decrease"` steps by one `[V]` (GT.tab_stub_indent.html). `summary_rows` and `grand_summary_rows` compute and add summary rows `[V]` (reference index). `tab_row_group` (groups from a row selection) exists in R gt `[U]` but not in the Python package `[V]` (page 404, not in the index).
  Principle: a group title is not a row of the data; it comes from a column. Indent is a property of a row, set by a verb.
- **pandas Styler.** The structure is the index: a MultiIndex is drawn sparsified (`sparse_index`), levels can be hidden (`hide(axis="index", level=)`). No indent, no title rows. `[U]`
  Principle: what our MultiIndex route already does.
- **flextable (R).** `as_grouped_data(x, groups=)` turns a group column into title rows, then `as_flextable` draws them. Indent is left padding on selected cells (`padding(i=, j=, padding.left=)`). `[U]`
  **huxtable (R).** `insert_row`, `add_rows`: insertion returns a new table; indent via `left_padding`. `[U]`
  Principle: group titles from a column, or by explicit insertion; indent is cell padding.
- **LaTeX booktabs.** Rows are plain. A group title is a row with `\multicolumn{n}{l}{Revenue}`; indent is space in the label (`\quad`); `\addlinespace` adds space between rows, not a row. `[U]`
  Principle: three different things: a full-width title row, a label property, and a gap.
- **Excel outlines.** Each row has an outline level (1 to 8), set by "Group" on selected rows, independent of the cell values. Summary rows stand below or above their detail, one setting for the sheet. Indent is a cell format (`IndentLevel`). `[U]`
  Principle: the level is per row and set on a selection; the summary position is a global rule.

Common ground: (1) indent is a per-row property, set on a selection; (2) group titles come either from a column of the data or from an explicit insertion; (3) nobody encodes titles as fillers in a hierarchical key, except pandas, which has no title rows.

## 3. Candidate models

Three facts shape every candidate:

- **Indent does not change the grid.** It changes `levels`, which the row style draws as padding in em. It can happen at any time, also after layers exist.
- **A title or space row changes the grid.** Drawn positions after it shift by one. `Selection` holds a `TableSpec` and drawn positions (`Cells.positions`); the back end holds per-position state: the matplotlib cells (changed by `Selection.set`), `Table._span_texts`, `Sizes.rows`, `Sizes.span_texts`, `Sizes.content`, `_row_heights`, and every layer's selection.
- **A parent is not a separate fact.** A parent is a row followed by rows with a larger level. `parents` can be derived from `levels`, as Excel does. Subtotals are plain data rows; their look comes from `bold` and `rule`.

So the hard question in each candidate is only: when is a title or space row inserted, and what happens to what was built on the old grid.

### (a) Verbs on selections

New verbs: `indent`, `insert_title`, `insert_space`.

```python
# income statement: a flat index
income = pd.DataFrame({...}, index=["Products", "Services", "Licences", "Total revenue",
                                    "Staff", "Materials", "Other", "Total costs",
                                    "Operating result"])
t = mtl.table(income, ax=ax, header=mtl.booktabs, formats=..., fontsize=11)
t.rows["Products"].insert_title("Revenue")
t.rows["Staff"].insert_title("Costs")
subtotals = ["Total revenue", "Total costs"]
t.loc[subtotals, :].rule("above", linewidth=0.6, color="0.4")
t.rows[subtotals].bold()
t.rows["Operating result"].bold().rule("above")
```

```python
# regional statistics: regions and districts in one flat index
regions = pd.DataFrame({...}, index=["North", "Hillford", "Lakeside", "Northgate",
                                     "South", "Saltmarsh", "Elmbridge", "Redcliff"])
t = mtl.table(regions, ax=ax, theme="report", na_rep="[x]", fontsize=11)
t.rows[["North", "South"]].bold()
t.rows[lambda d: ~d.index.isin(["North", "South"])].indent()
```

```python
# groupby with a MultiIndex: the automatic route, unchanged
by_shop = sales.groupby(["region", "shop"])[["revenue"]].sum()
t = mtl.table(by_shop, rows=mtl.title_rows)
# or flat, with verbs; shop names repeat, so select by position
t = mtl.table(by_shop.droplevel(0))
t.iloc[0].insert_title("North")
t.iloc[2].insert_title("South")
```

Verb pattern:
- `indent(sel, steps=1)`: natural mode per row; takes no `per=`; returns the selection. It writes the table's `RowLayout.levels` of the selected rows (relative, clamped at 0, as great_tables' `"increase"`). Works on any selection with label cells or body cells; it acts on their rows.
- `insert_title(sel, text, where="above")`, `insert_space(sel, where="above", height=1.0)`: natural mode per group (one row above the first selected row, or below the last); no `per=` (`refuse_per`). `where` as in `rule("above")`.
- `insert_*` is a new name family: "changes the drawn rows". It is not `add_*`, which adds a separate object. It returns the selection, bound to the new grid, so `t.rows[revenue].insert_title("Revenue").indent()` chains. The new row is reached with `t.titles["Revenue"]`.

Selection engine: the engine stays pure; `RowLayout` gains no new fields. `insert_title` writes `title_rows`, `insert_space` writes `empty_rows`; the engine already handles both. `t.loc`, `t.iloc` and `t.data` do not change, so masks and keys still work. Only `t.cells` positions shift, as today with title rows.

Selections taken before an insert (the hard part). Three strategies:

| Strategy | What happens | Cost |
|---|---|---|
| S1 re-key in place | Shift the matplotlib cells and every per-position registry; remap every layer's selection through its `Track`s. Old selections remap on use. | about 5 to 7 days; every new registry must remember to remap; high risk |
| S2 structure first | `insert_*` rebuilds the grid from the new `RowLayout` with the same `table()` arguments (theme, header and row style included), in the same `Table` object. It raises if the user already styled the table (any `set`, `bold`, layer, `add_*`). Old selections raise a clear error on use: "selection taken before insert_title; select again". | about 2 to 3 days; low risk |
| S3 remap on use | as S2, but an old selection is mapped to the new grid through its `Track`s (old drawn row → `Track` → new drawn row) instead of raising | S2 plus about 1 day |

With S2, two choke points are enough for the check: `Selection.set` and `Layer.__init__` (every verb draws through one of them). The "styled" flag is set only by user calls after `table()` returns, so the theme's own `set` calls do not count.

Interactions:
- Report theme: a rebuild runs the theme again, so the bottom rule and alignment follow the new last row.
- Content layers: they are layers, so under S2 they come after the structure.
- `t.frame`: lives outside the grid and reads the table's extent at draw; it survives a rebuild.
- Title look: an inserted title takes `title_props` of the table's `RowStyle`; with no row style, bold, as `mtl.title_rows`.
- `label_columns` style: has no title rows; `insert_title` raises there.
- Repeated labels (`"Bakery"` in two regions): `t.rows["Bakery"]` selects both. The user selects by position, or keeps the MultiIndex.

Public names added: `indent`, `insert_title`, `insert_space` (functions and `Selection` methods). Renamed: none (the presets are already `indented_rows`, `title_rows`, `label_columns`). Word clash to note: `RowStyle.indent` is the step width in em, `indent(steps=)` sets the steps.

Cost: `indent` about 1 day; `insert_*` with S2 about 2 to 3 days; tests and two examples about 1 day.

### (b) A declarative row spec in `table()`

The structure is an argument; it is resolved before anything is drawn.

```python
t = mtl.table(
    income, header=mtl.booktabs, formats=...,
    titles={"Products": "Revenue", "Staff": "Costs"},   # row key -> title above it
)
t.rows["Operating result"].bold().rule("above")
```

```python
t = mtl.table(regions, theme="report",
              indent={"Hillford": 1, "Lakeside": 1, "Northgate": 1,
                      "Saltmarsh": 1, "Elmbridge": 1, "Redcliff": 1})
```

```python
t = mtl.table(by_shop, rows=mtl.title_rows)   # MultiIndex: unchanged
```

A variant as great_tables' row groups: `groups={"Revenue": ["Products", ..., "Total revenue"], "Costs": [...]}`; the rows of a group must be adjacent, in data order.

Verb pattern: none; these are build arguments, like `empty_cols=` and `formats=`. Selection engine: the keys resolve with the engine on the data (`keys.rows`) before the spec exists, so nothing ever shifts and no selection is stale. Theme, layers, frame: no interaction. Public names: three keywords on `table()` (`titles=`, `indent=`, `spaces=`), no new verbs. Cost about 1 to 1.5 days.

Against: `table()` already has 13 keywords; keys in a dict are not selections, so `pd.col`, masks and functions need a second path; it is not the verb style the owner asked for.

### (c) A column of the data as the group or level

As great_tables' `groupname_col`: the structure is data, but in plain columns, not in fillers of the index.

```python
income_long = pd.DataFrame({
    "section": ["Revenue"] * 4 + ["Costs"] * 4 + [None],
    "item": ["Products", "Services", "Licences", "Total revenue",
             "Staff", "Materials", "Other", "Total costs", "Operating result"],
    "2024": [...], "2025": [...],
})
t = mtl.table(income_long, labels="item", groups="section")
```

```python
regions["level"] = [0, 1, 1, 1, 0, 1, 1, 1]
t = mtl.table(regions, levels="level")      # the column is not drawn
```

```python
t = mtl.table(by_shop.reset_index(level=0), groups="region")   # one title per run
```

Rules: a new title at each run of equal values (we keep data order; great_tables sorts groups by first appearance); a missing value means no title. `labels=` sets the index from a column, so `t.loc` keys are the item names.

Verb pattern and engine: as (b), resolved before drawing, nothing shifts. Fits tidy data and SQL output well. Public names: keywords `labels=`, `groups=`, `levels=` on `table()`. Cost about 1 day on top of (b), or 1.5 days alone.

Against: a column that is not drawn is a second way to hide structure in the data; the regional example needs an extra column for something a verb says in one line.

### (d) Keep the MultiIndex as the one model, with a builder

A small builder writes the MultiIndex, fillers and markers for the user.

```python
index = mtl.row_index(
    mtl.title("Revenue", ["Products", "Services", "Licences", "Total revenue"]),
    mtl.title("Costs", ["Staff", "Materials", "Other", "Total costs"]),
    "Operating result",
)
income = pd.DataFrame({...}, index=index)
```

```python
index = mtl.row_index(
    mtl.parent("North", ["Hillford", "Lakeside", "Northgate"]),
    mtl.parent("South", ["Saltmarsh", "Elmbridge", "Redcliff"]),
)
```

```python
t = mtl.table(by_shop, rows=mtl.title_rows)   # unchanged
```

Verb pattern and engine: no change; one model. Public names: `row_index`, `title`, `parent`, `space` (four names; `title` is close to `Table.titles` and `frame.set_title`). Cost about 1 day.

Against: the keys stay tuples (`t.rows[[("Revenue", "Total revenue")]]`), so selecting is as hard as before; a groupby result still needs the user's own index surgery. It hides the pain at build time only.

### Comparison

| | (a) verbs, S2 | (b) row spec | (c) group column | (d) builder |
|---|---|---|---|---|
| Plain labels in `t.loc` | yes | yes | yes | no (tuples) |
| Works after `table()` | indent: always; insert: before styling | no | no | no |
| Selections can go stale | yes, clear error | no | no | no |
| New public names | 3 verbs | 3 keywords | 3 keywords | 4 functions |
| Fits the verb pattern | yes (new `insert_*` family) | no | no | no |
| Cost | 3 to 5 days | 1 to 1.5 days | 1 to 1.5 days | 1 day |

## 4. Recommendation

Take (a) with strategy S2, and keep the MultiIndex route as it is.

Rationale:
- Indent is a row property in every system surveyed; a verb on a selection is the natural form, and it costs little because it never changes the grid.
- Title and space rows change the grid. "Structure first, then style" is the order of LaTeX, great_tables and huxtable, and it is easy to say in one error message. S2 gets the owner's verbs without the risk of S1.
- The MultiIndex route stays the automatic route: a two-key groupby draws with no code. Both routes write the same `RowLayout`.
- (b) and (c) are cheap but add keywords to an already long `table()` and are not verbs. (c) can come later, if tidy-data users ask; it would write the same `RowLayout`.
- (d) does not fix selection by tuples, which is the daily pain.

### API sketch

```python
mtl.indent(sel, steps=1)                    # sel.indent(steps=1); per row; returns sel
mtl.insert_title(sel, text, where="above")  # sel.insert_title(...); one row; returns sel, rebound
mtl.insert_space(sel, where="above", height=1.0)
t.titles["Revenue"]                         # unchanged: select a title row by its text
```

- `indent`: `steps` is relative; negative steps reduce the level; the result is clamped at 0. Allowed at any time. The label column refits at the next draw (sizes at draw).
- `insert_title` and `insert_space`: allowed only on an unstyled table; else `RuntimeError` ("insert rows before you style the table: ..."). A selection taken before an insert raises `ValueError` on use.
- `RowLayout.parents` is derived from `levels` for rows that the verbs changed, so `RowStyle(parent_bold=True)` works on both routes.
- Architecture: one new name family line, "`insert_*` changes the drawn rows of the table and returns the selection, rebound".

### Migration of examples

| Example | Change |
|---|---|
| `design/plot_0_financial_summary` | flat index, `insert_title` twice; plain-label selections (the ROADMAP done-when) |
| `design/plot_2_regional_statistics` | removed in the gallery consolidation (2026-12-18); show `indent` on districts in the rows section instead |
| `rows/plot_0`, `plot_1`, `plot_2` | keep: they document the MultiIndex route. The title-rows page (`rows/plot_2_title_rows`) shows `insert_title` next to the MultiIndex form |
| README | keep `from_product`: it is the shortest form |
| `tables/*`, `headers/*`, `selections/*` | no change |
| `chart_links/plot_0_cell_centres` (the chart row) | keep `"_chart"`, or `t.iloc[-1].insert_space(where="below")` (open question 5) |

CHANGELOG: "Added" only; no breaking change.

## 5. Open questions for the owner

1. **Model.** (a) verbs (recommended), (b) row spec in `table()`, (c) group column, or (d) builder? Or (a) now and (c) later?
2. **Inserts after styling.** S2: raise after the first `set` or layer (recommended), S3: S2 and remap old selections, or S1: allow inserts at any time (about a week)?
3. **Return value of `insert_*`.** The selection, rebound (recommended, chains with `.indent()`), or the new title row (as `add_*`)?
4. **`indent` steps.** Relative steps (recommended, as great_tables' "increase"), or an absolute level (`indent(level=1)`), or both (`steps=` and `level=`)?
5. **Space rows.** `insert_space` now (recommended; LaTeX's `\addlinespace`), or later? Should a space row get a key so `t.rows[...]` can select it, as `"_chart"` does today, or is `t.cells` enough?
6. **Title look without a row style.** Bold, as `title_rows` (recommended), or plain?
7. **Subtotals.** Leave them to the user's data plus `bold` and `rule` (recommended), or plan a verb as great_tables' `summary_rows` later?
8. **Two examples.** Move both design examples to the verbs (recommended), or only the income statement?

## 6. Owner answers (2026-12-18 and 2026-12-19)

1. Model: verbs (a). The MultiIndex route stays as it is.
2. Inserts after styling: only before styling (S2), else `RuntimeError`. A selection taken before an insert raises `ValueError` on use.
3. `insert_*` returns the new row, as `add_*` verbs return what they add (not the selection).
4. `indent`: relative steps, clamped at 0.
5. Names (owner, 2026-12-19): `indent(sel, steps=1)`, `insert_title_row(sel, text, where="above")`, `insert_empty_row(sel, where="above", height=1.0)`. "Title row" and "empty row" are the package's existing terms: one term per concept. The position stays an argument, as in `rule("above")`.

Defaults taken for questions 5 to 8 (the owner did not answer them; change them if they are wrong):

- Question 5: `insert_empty_row` is built now. An inserted empty row has no key; `t.cells` or the returned selection reaches it. Keyed empty rows of the index (`"_chart"`) work as before.
- Question 6: without a row style an inserted title is bold and flush left, as with `title_rows`. With a row style it takes the style's `title_props` (so it is not bold under `indented_rows`).
- Question 7: subtotals are left to the data plus `bold` and `rule`; no summary verb.
- Question 8: the income statement (`design/plot_0_financial_summary`) uses a plain index and `insert_title_row`. The regional statistics example was removed in the gallery consolidation, so `indent` is shown in the rows section (`rows/plot_1_row_layout`), and the insert verbs next to the MultiIndex form (`rows/plot_2_title_rows`).

### As built

- Code: verbs in `structure.py`; the work in `_structure.py`; `_table._draw` draws a grid from the resolved arguments of `table` (`_Build`), also again in the same `Table`.
- Structure first: `Table._use` is called by `Selection.set` and `Layer.__init__`. It notes the first styling after `table` returned and checks that the selection's spec is the table's current spec; `Selection.get_table` checks the spec too, so `transform`, `values`, `texts`, `where` and the verbs raise on a stale selection. The table's own `set` calls (header and row style, theme, `label_width`, Styler) do not count. Frame texts (`t.frame`, `add_note`) do not count and move to the new grid.
- An `align_*` call also blocks the insert verbs (`RuntimeError`): its hook holds the sizes of the old grid.
- `indent` keeps the spec, so selections stay valid. It writes the new levels and parents into the layout of the spec (`t.spec.rows`). A row is a parent if the next row has a larger level; this is derived for the changed rows and the row above each, other rows keep what the index gave.
- Without a row style, the first `indent` draws the labels as `indented_rows` does: left-aligned, 1 em per step, the levels of a row MultiIndex included.
- Order between two data rows is the engine's: empty rows, then title rows, then the data row. So `where="below"` puts a title row below the empty rows that stand above the next data row. A title row below the last data row raises `ValueError`: the engine has no title after the last row.
- The reference row is a data row; for `where="above"` also a title row (the new title stands above it). A header row or an empty row raises `ValueError`.
- `label_columns` raises `ValueError` for all three verbs; a wrapped plottable table raises `NotImplementedError`.
