# Architecture

## Public interface

- Every public name is importable from `mpltablekit`; modules are internal.
- A public function whose first parameter is a selection or a table also exists as a method of the same name: `mtk.shade(sel)` is `sel.shade()`, `mtk.align_below(t, ax)` is `t.align_below(ax)`. The method is a delegate with the function's signature that imports the module inside it; `tools/write_methods.py` writes these methods, so run it after a change of a signature. `tests/test_public_api.py` checks this. Exceptions: `selection_transform` (the property `Selection.transform`), `map_cells` (its first parameter is the layer) and the short `Table.plot` for `plot_column`. One method has no function: `Selection.map`, since `mtk.map` would shadow the builtin on a star import. (owner, 2026-12-18) `Selection.inset` is no verb but narrows a selection, as `where`: every element reads `Selection.transform`, so an inset only swaps that transform (2026-12-29)

The package does not read a pandas Styler (owner, 2026-12-21; it did until 0.2.0): `table` takes a DataFrame, and `formats=`, `set` and the verbs do what a Styler does. The vocabulary (`highlight_*`, `axis`, `na_rep`, `apply`) still follows pandas' `Styler`.

Layers that draw on the box of a selection (`shade`, `outline`, `rule`, `annotate`, `add_badge`) take `per=`: `"block"` (default; one shape per rectangular block of adjacent cells, taken in reading order), `"cell"`, `"box"` (the bounding box, gaps included), and for `outline` also `"region"` (the stepped outer border). Title and empty rows do not split a block. Ask the owner before adding a value. (owner, 2026-12-18)

Names form families by their first word, so they sort together in autocompletion and on the API page (owner, 2026-12-18):
- `add_*` adds a new, separate object to the table: an axes, a note, a footnote, a bracket, a badge, a colour key, a connection (as `Figure.add_axes`).
- A plain verb draws on the box of the selected cells: `shade`, `outline`, `rule`, `span`, `annotate`, `heat`.
- A plural noun draws one mark in each cell by its value: `data_bars`, `icons`, `delta_arrows` (as `Axes.bar`, `Axes.errorbar`).
- `insert_*` changes the drawn rows of the table and returns the new rows: `insert_title_row`, `insert_empty_row`. The table draws its grid again, so they come before any styling (`devdocs/design-row-structure.md`). `indent` changes a row property, not the drawn rows, and returns the selection. (owner, 2026-12-19)
- `highlight_*` shades each cell whose value meets a condition, with the names and `axis` of pandas' `Styler`: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null`. Each is `Selection.where` with a condition, then one patch per cell.
- Other families: `align_*`, `cell_*` (chart functions for `plot_column`), `expand_*` and `breaks_*` (header expanders). A new name joins a family where it fits.

Each verb has a natural mode, stated in one sentence ("Natural mode: ...") at the top of its docstring (owner, 2026-12-18: `per=` is the one switch; no `sel.each` proxy):
- Per column of the selection, no `per=`: `align_decimals` (the one `align_*` name that takes a selection; the others place a table).
- Per cell, no `per=`: `set`, `bold`, `italic`, `color`, `heat`, `map_cells`, `data_bars`, `icons`, `delta_arrows`, `highlight_*`, `plot_column`, `add_footnote`, `add_color_key`.
- Per row, no `per=`: `indent` (each data row with a selected cell, once).
- Per group, no `per=`: `span`, `add_bracket`, `add_axes`, `add_row_axes`, `add_column_axes`, `add_connection`, `insert_title_row`, `insert_empty_row` (one row above the first selected row or below the last). `span` and `add_bracket` raise a `TypeError` on `per=`, since their `**props` would take it; `span` also raises on a selection with gaps, while `add_bracket` spans the gaps.
- Switchable with `per=` (default `"block"`): `shade`, `outline`, `rule`, `annotate`, `add_badge`. On a rectangle every value but `"cell"` draws the one shape it drew before `per=`.

## Selection engine and verbs (load-bearing, owner 2026-12-18)
- The package is a selection engine plus verbs. The engine (`_select/`) turns a key into drawn cells: a frozen `Cells` of positions. `grid.Selection` subclasses `Cells`, binds it to a drawn table and adds a transform that follows the layout. Verbs (`set`, the layers, the chart links) act on a selection.
- The engine imports pandas and numpy only, and nothing from the parent package, so it can become a package of its own (owner via chartbridge, 2026-12-18). `tests/test_select_engine.py` imports it with an empty stand-in for `mpltablekit` and checks that no matplotlib module loads.
- Keys mirror pandas: labels, masks, functions of `t.data`, `pd.col` expressions. Where pandas has no answer (row-index levels, header levels) the engine extends the same vocabulary, not a new one.
- Verbs see only positions, never keys; the engine never draws. A new way to select then works with every verb, and a new verb with every selection. The one shared rule for verbs is how they draw on a selection with gaps (`per=`).

## Verb pattern (load-bearing, owner 2026-12-18)
One pattern under every verb, built in or written by a user.
- **Signature.** `verb(selection, *args, per=..., **props) -> Selection`. The first parameter is a `Selection`; `props` are matplotlib properties of the artists.
- **Reads only public members.** `selection.values`, `positions`, `iter_cells()`, `transform` (the cells' box as (0, 0)-(1, 1)), and the verb toolkit: `Selection.split(per)`, `refuse_per(verb, props)`, `Selection.get_table()`, `get_axes()`, `get_figure()` (each raises `ValueError` on an unbound selection), and the drawing-order bands. `tests/test_verb_imports.py` checks that the verb modules import no private name of another package module; its `EXCEPTIONS` lists the few left, with reasons.
- **Splits by `per=` the same way.** A verb that can draw per cell, block or box calls `parts = selection.split(per)`; it draws one layer on each part and, with more than one part, combines them in a `LayerGroup` under its label. A group-only verb takes no `per=` and calls `refuse_per(name, props)` first, which raises `TypeError`. Its docstring names its natural mode.
- **Values may be callables.** A property given as a callable is called once per cell with the cell's value (`map_cells`, `Selection.set`). `selection.values` gives header and label cells their labels; a verb that draws by data values keeps the body cells, whose `keys()` are not None.
- **A function instead of a verb.** `Selection.map(func)` calls a function per cell with the value (returns a box or None) or, with `pass_cell=True`, with the cell; `apply(func, axis=0 | 1 | None)` calls it per column, row or whole selection, with a `Selection`. Such a function acts with the verbs. No operator types and no dict results (owner, 2026-12-21).
- **Draws through a base layer.** Artists live in selection coordinates and go into `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, a `LayerGroup`, or a plain `Layer(selection, artists)` for artists the verb makes itself. `Layer` adds an artist that is in no figure yet to the table's axes, unclipped; set properties after it, so a given `clip_on` wins. A layer joins `Table.layers` when it is made, so `remove()` and `Table.artists` work for every verb. Artists that do not ride on `selection.transform` (display coordinates) are placed again in an override of `Layer.update_positions()`, which the table calls after each layout; never a hook of its own on the back end.
- **Names its layers.** The verb labels its layer with its own name (`layer.set_label("shade")`, or `LayerGroup(..., label="shade")`), and the parts of a combined layer with their role (`"bars"`, `"zero_lines"`, `"box"`, `"text"`). `t.layers["shade"]` and `group["bars"]` select by label; no attribute per role.
- **Combines with `LayerGroup`.** A group holds its layers (each knows its `parent`), nests, is a sequence (`len`, iteration, `g[i]`, `g[i:j]`), and its `artists` are live. Parts made by `per=` go into one group under the verb's label.
- **Makes room through a content layer.** A layer in the layout (`Layer.set_in_layout`) reports `get_required_width` and `get_required_height`, hides its cells' texts and draws at `CONTENT_ZORDER` (`devdocs/design-content-layers.md`). `TextLayer`, `ImageLayer` and `CellContent` (an `offsetbox` tree on an `AnnotationBbox`) take `in_layout=`; `CellContent` is in the layout by default and its texts follow the cell font size. A verb that wants room builds a `CellContent` (as `icons(in_layout=True)`), not a layer of its own.
- **Stacks by the public bands.** `FILL_ZORDER` (0.5), `TABLE_ZORDER` (2.5, cell edges and texts), `CONTENT_ZORDER` (2.51, content layers), `SPAN_ZORDER` (2.55), `HEADER_RULE_ZORDER` (2.6), `OUTLINE_ZORDER` (2.7), `TEXT_ZORDER` (3), defined in `_backend.py`; never a literal z-order.
- **Returns the selection** (owner, 2026-12-18), so verbs chain: `t.loc[...].shade().outline()`. The layer stays reachable through the table: `t.layers["shade"][-1]`, or `sel.layers`, the layers whose selection shares at least one cell with `sel` (overlap, not containment, so a layer over the whole table is found from any of its cells). An `add_*` verb returns what it adds: `add_axes`, `add_row_axes`, `add_column_axes` their `Axes`, `add_bracket`, `add_badge`, `add_footnote`, `add_color_key`, `add_connection` (and `Table.add_note`) their layer.
- **Shortcuts for `set`.** `bold`, `italic` and `color` set one `set` property each and take a value, a mapping of cell values (missing key: cell unchanged) or a function; a mapping only here, not in `set`, where some properties take a dict.
- **Is a method too.** Each built-in verb is a `Selection` method of the same name (function = method rule). A user verb becomes one by `mtk.Selection.name = verb`.
Not verbs: cell painters `cell_*(ax, value, ...)` draw into an axes from `add_axes`; table operations (`add_note`, `align_*`) take a `Table`; `expand_*` and `breaks_*` produce keys.

## Modules of the engine

| Module | Holds |
|---|---|
| `_select/spec.py` | `TableSpec`, `Region`, `Track`: what is drawn where |
| `_select/headers.py`, `_select/rows.py` | `HeaderLayout`, `RowLayout` (pure layouts), the header and row styles and presets as data |
| `_select/periods.py` | Periods read from column labels, for the header expanders |
| `_select/cells.py` | `Cells`: positions, `rows`, `cols`, `blocks()`, `iter_cells()`, `\|`, `&`, `-`, `where(cond, data)` |
| `_select/keys.py` | Selectors `loc`, `iloc`, `cells`, `rows`, `header`, `labels`, `titles`, `body`, each `(spec, key, data=None) -> Cells` (`body` takes no key); `Indexer(spec, select, data=None, wrap=None)` for the `x.loc[...]` syntax |
| `_select/pdcol.py` | Evaluation of functions and `pd.col` expressions on keys (private pandas API, `tests/test_pandas_col.py`) |
| `grid.py` | `Selection(Cells)`: bound to a `Table`, with `transform`, `values`, `set`, `where(cond)` and the verb methods |

`Table` makes its indexers with `Indexer(..., wrap=Selection._of)`, so `t.loc[...]` returns a bound `Selection`.

## Docs

Sphinx with sphinx-gallery and the pydata-sphinx-theme. `docs/conf.py` holds the configuration. Pages in `docs/*.md` are Markdown (myst-parser); `docs/api.md` renders the docstrings with autodoc and numpydoc. Build: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` (strict: a warning fails the build). `.github/workflows/docs.yml` runs the same build and deploys `docs/_build/html` to GitHub Pages on a push to main.

The docs are framed by the model "select cells, then say what happens to them" (owner, 2026-12-21): the README, the start page, the gallery sections and `docs/api.md` follow its steps, and `docs/_static/model.svg` draws it. The example code of the README and `docs/index.md` is the same. The figure at the top of both is `docs/assets/showcase.png`, drawn from the README's "Example" code by `tools/readme_figure.py`: run it after that code changes. `tests/test_readme.py` runs every Python block of the README.

For agents, the build also writes `llms.txt` (an index, llmstxt.org), `llms-full.txt` (all pages in one file) and a Markdown copy of each page (`page.html.md`, `page.md`), with the extension `sphinx_llm.txt` (sphinx-llm). Its Markdown builder warns "unknown node type" for nodes it skips (gallery images, abbreviations, numpydoc classifiers); a filter in `conf.py` drops only these warnings. The description at the top of `llms.txt` is `llms_txt_details` in `conf.py`: update it when the core API changes.

## Gallery

sphinx-gallery (`docs/conf.py` → `sphinx_gallery_conf`) runs every `plot_*.py` under `examples/` recursively and writes the pages to `docs/auto_examples/` (generated, gitignored). One subfolder is one section. Each section opens with one rich example and keeps few pages: a page shows several features in `# %%` cells rather than one feature per page (owner, 2026-12-18: 70 examples cut to 36). Sections follow `subsection_order` in `docs/conf.py`, in the order of the model: draw, select, act, then headers and rows, charts, own verbs, whole pieces, other back ends (owner, 2026-12-21); a new folder must be added there. Examples within a section sort by file name (`FileNameSortKey`). The scraper `docs/_scraper.py` saves each figure with `bbox_inches="tight"`, so the cards show little empty space.

### Where files go

| Example | Directory |
|---|---|
| Draw a table: `mtk.table`, themes, `formats`, sizes | `examples/tables/` |
| Select cells: `loc`, `iloc`, `cells`, `rows`, conditions, `transform` | `examples/selections/` |
| Say what happens to the cells: `set`, draw by value, shapes, `add_*` | `examples/cells/` |
| Headers and row labels: styles, layouts, inserted rows | `examples/layout/` |
| Tables and charts: charts in cells, alignment, axes on cell centres, connectors | `examples/charts/` |
| Your own verbs and layers | `examples/own/` |
| Report tables built to the design guidelines G1-G15 | `examples/design/` |
| Showcases: matrices, calendars, and creative layers with a verb of the example's own | `examples/creative/` |
| Other back ends (blume, plottable) | `examples/integrations/` |
| Known limitation or caveat | `examples/known_limitations/` (add it to `subsection_order`) |

Every folder under `examples/` needs a `GALLERY_HEADER.rst`: sphinx-gallery leaves a folder without one out of the gallery. Its text is the section intro: a title underlined with `-` (the root `examples/GALLERY_HEADER.rst` with `=`), then one paragraph.

### Data and look (owner, 2026-12-18)
- Use made-up, neutral data with varied themes (shop sales, city weather, a sports league, lab readings, random numbers from a seeded `rng`).
- Thumbnails are cards of 400 x 280 px (aspect about 1.4). The thumbnail figure (the first, or the one named by `# sphinx_gallery_thumbnail_number = N`) has an aspect between 4:3 and 3:2, e.g. `figsize=(6, 4.2)`, and a small table (at most about 6 columns and 8 rows) that fills it. Show wide tables in a later figure.
- An example is self-contained: copied alone, it runs. It imports only installed packages and top-level `mpltablekit` names (`import mpltablekit as mtk`), no helper module from `examples/` and no `mpltablekit.<module>`. `tests/test_examples_self_contained.py` checks this.
- One look across sections: `fontsize=11` for a table that fills its figure (10 in multi-panel figures); a light shade `#e3eef8`, accent blue `#4a7ab5` and accent red `#c0504d`; grey `0.75` for plain bars; titles of code keys in monospace.
- No example hides values by covering them (a black box or a span over the cells): in PDF and SVG the covered text stays in the file and can be copied. To leave a value out, leave it out of the data (`formats=`); the `span` docstring says so too. (owner, 2026-12-18)
- An example should look finished: readable font size, no clipped text, little empty space around the table.

### File names
- `plot_<N>_<short_slug>.py`: numbered, for ordered examples. Use the number prefix when order matters.
- `plot_<short_slug>.py`: un-numbered, for showcase examples.

### File structure

All text is reST, not Markdown: sphinx-gallery copies the docstring and the text cells into a generated `.rst` page.

```python
"""
<Page title: the gallery card title and the H1 heading>
=======================================================

<One or two sentences on what this example shows.>
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablekit as mtk

# %%
# Sub-heading
# -----------
# Text of the cell.

# ... plotting code ...

_ = plt.tight_layout()
```

1. The module docstring comes first: the title, underlined with `=` as long as the title, then the text.
2. A `# %%` line goes directly before the imports. Further `# %%` lines start new cells; their comment lines are the cell text, and a line underlined with `-` is a sub-heading.
3. The last line is `_ = plt.tight_layout()`, in a cell that draws a figure: in a cell without one it adds an empty figure.
4. No `plt.show()`: sphinx-gallery captures the figures itself.
5. Figure size as in "Data and look": between 4:3 and 3:2, e.g. `figsize=(6, 4.2)`.
6. Each cell that draws a figure builds it completely: sphinx-gallery saves and closes the figures at the end of each cell, so a layer added in a later cell does not show. A later cell starts a new figure.
7. A cell's last line must not be a bare call that returns an object, or assign it to `_`. (`capture_repr` is off in `docs/conf.py`, so it would not be printed, but the habit keeps examples portable.)

### Docstring prose
- First line after the title: one declarative sentence that states the feature.
- Parameter and function names in double backticks, e.g. ``` ``zorder`` ```.
- Known-limitation files may use reST sub-headings (`Workarounds` underlined with `-`).
