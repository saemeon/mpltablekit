# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Verb toolkit public](#verb-toolkit-public)
## Todo
- [ ] [Verb pattern decided](#verb-pattern-decided)
- [ ] [Base layers complete and composable](#base-layers-complete-and-composable)
- [ ] [Own-verb gallery example](#own-verb-gallery-example)
- [ ] [Engine import without matplotlib](#engine-import-without-matplotlib)
## Review
## Ideas
- Core: make the `Selection` methods from the verb functions by one mechanism, with real signatures (IDE completion, `help`), which a user verb can use too; replaces the 27 hand-written `(*args, **kwargs)` delegates in `grid.py`. Form open: direct method, or an accessor as pandas' `register_dataframe_accessor`. Owner (2026-12-18): maybe.
- Core: `Selection.set` takes a callable for any property, called once per cell with the cell's value, as `map_cells` does for layer parameters (owner, 2026-12-18: generic, no new `Selection.map` name). Open: cells without a value (header, label, NaN): skip them as `na_action="ignore"`, or call with None. Today `set(color=lambda v: ...)` raises ValueError. From an outside review (Gemini, 2026-12-18).
- Core: wrap or shorten long text in a fixed-width column (`wrap=True`, or an ellipsis at a maximum width); matplotlib's own `Text(wrap=True)` wraps at the figure edge, not at the cell. From the same review.
- Docs: the method forms of the verbs (`Selection.shade`, `outline`, `heat`, `add_axes`, `add_connection`, ...) have `(*args, **kwargs)` signatures and are not listed under `Selection`; give them the function's signature (IDE completion, `help`) and list them. From the same review.
- Docs: list the values of the presets (`booktabs`, `boxed`, `grouped`, `plain_header`, `indented_rows`, `title_rows`, `label_columns`) in the API reference. From the same review.
- Docs: a sphinx-gallery mini-gallery (`.. minigallery::`, backreferences) next to each verb and layer in the API reference. From the same review.
- Core: `Table.clear_layers()` or removal by name; each layer already has `.remove()`. From the same review; low priority.
- Layers: an outline on the outer edge of the table lies half outside it and looks thinner there (e.g. `layers/plot_6_highlights`); an inward offset of half the line width on outer edges would even it out. From the coordinator, merging the outlines worker.
- Engine: a second `TableSpec` constructor from a row index, a column index and plain title-row and empty-row lists, for hosts without a DataFrame (e.g. chartbridge). A thin classmethod; the dataclass constructor already takes no DataFrame. Waiting on the owner.
- Backends: blume's label pad is `fontsize * 0.7` used as pixels, so it changes with dpi (about 0.5 em at 100 dpi). From the label-pad worker.
- Layers: `square=True` (selection transform, `PatchLayer`) uses the longer side; an option for the shorter side would keep a circle inside a wide cell. From the gallery worker.
- Core: `set(text=...)` works because `text` is a `Text` property, but `set` does not document it; document it or add a cleaner way to write a label in an empty cell. From the chart-row worker.
- Gallery: `chart_links/plot_0_trend_across_rows.py` could use an empty chart row instead of a labelled "Trend" row. From the chart-row worker.
- Core: `Selection.values` gives None for header cells and for missing body values alike; a helper for "body cells with values" would save each feature from checking `spec.region`. From the highlight worker.

## Topics

### Uses of the core
Owner (2026-12-18): expand the gallery and build what the ideas need, while 0.2 finishes; the owner reviews the docs later. Names decided by the coordinator (pandas and matplotlib vocabulary), logged.

### Pluggable verbs
Goal (owner, 2026-12-18): one simple pattern under the whole package, clearly defined, so a user's own verb is equal to a built-in one. Pattern draft: `devdocs/architecture.md`, "Verb pattern".

#### Verb pattern decided
done when: the return rule is decided, the draft in `devdocs/architecture.md` is marked load-bearing
- [x] Owner (2026-12-18): likes the pattern.
- [ ] Q: What does a verb return? (a) the selection, so verbs chain (`t.loc[...].shade().outline()`); the layer stays reachable through the table; (b) the layer, as now (matplotlib's habit); (c) the layer, with the verbs also on the layer, forwarded to its selection (clash: `Layer.set` sets artist properties, `Selection.set` cell properties). Evidence: 124 of about 130 verb calls in the gallery discard the result with `_ =`.
  - proposed: (a), with `Table.layers` (or the layers of a selection) for the rare handle; decides the `add_*axes` question with it
- [ ] Q: Should `add_axes`, `add_row_axes` and `add_column_axes` return an `AxesLayer` (with `.ax`) instead of an `Axes`, so every verb returns a layer? Breaking; alpha allows a hard cut.
  - proposed: settle together with the return rule; axes are the one case where the handle is always needed

#### Verb toolkit public
done when: the verbs need no private name from another module, a test checks the imports of every verb module, and the drawing-order bands are public
- [ ] Audit (coordinator, 2026-12-18): `brackets` uses `layers._axes`, `_figure`, `_place`, `_table`, `_refuse_per`, `_split`; `links` uses `_axes`, `_figure`, `_place`, `_table`; `footnotes` uses `layers._stack_below` and `_backend.get_axes`; `span` and `rule` use `TABLE_ZORDER` and `OUTLINE_ZORDER`. Own-module helpers (`_extreme`, `_icon_layers`, `_shade`) are fine.
- [ ] Public: the parts of a selection by `per=` (now `_split`), its axes, figure and table (now `_axes`, `_figure`, `_table`), the drawing-order bands (now constants in `_backend.py` and `_styles.py`). Names by the coordinator, logged.

#### Base layers complete and composable
done when: the owner approved a design for the base-layer level, and it is built: atoms and collections that nest and combine, enough for every built-in verb and the own-verb example
- [ ] Owner (2026-12-18): the base-layer level must be complete, so the whole package stands on a powerful core: atomic elements and collections that can be combined again.
- [ ] Today (coordinator audit): atoms `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`; collection `LayerGroup`, which takes layers (so it nests) but copies their artists once at construction, has no `len`, iteration, indexing or adding, and no way to combine (`a | b`). Groups get ad hoc roles (`_DataBars.bars`, `.zero_lines`; `heat` sets `.mappable`). No public refit contract for artists that follow a resize. No registry of layers on the table (needed for chaining, see the return question).
- [ ] First a design proposal from the worker of "Verb toolkit public" (same files), then the owner's go.

#### Own-verb gallery example
done when: a gallery example writes a verb with `per=`, a callable property and a drawing-order band, using only public names
- [ ] After "Verb toolkit public". Owner (2026-12-18): yes, a gallery example on how to extend the package.

### Public selection engine
Owner (2026-12-18): go for the engine items; the house package's table builder will use the engine (mpltablelayers>=0.2.0, pandas 3) and imports from `_select` behind a guard test until a release has public names.

#### Engine import without matplotlib
done when: importing the engine's public names does not load matplotlib (a test in a fresh interpreter checks `sys.modules`); owner to decide the approach before work starts
- [ ] Found by the house package's table port (2026-12-18): `import mpltablelayers` loads the drawing modules, so `Cells` and `TableSpec` pull in matplotlib; the house package's core must not import matplotlib and uses a lazy import as an exception for now.
- [ ] Options: (a) a lazy package `__init__` (PEP 562 `__getattr__`) so `from mpltablelayers import Cells` loads only `_select`; (b) the engine as a package of its own. (a) keeps the flat interface and is small; (b) is the later extraction.

### Other table outputs
After 0.2 (owner, 2026-12-18). Besides the matplotlib figure, export a table to other tools; the house-package exporter comes first.

#### Table outputs design
done when: a design note in `devdocs/` names the targets, what each export covers, and the internal description of the table they read; approved by the owner
- [ ] Scope (owner, 2026-12-18): an export covers structure and cell styling (headers, spans, title rows, notes, footnotes, `Selection.set` properties). Layers (brackets, connection lines, charts in cells, data bars) may be rudimentary or left out: going beyond other tools is why the library is built on matplotlib.
- [ ] The internal description of the table (`TableSpec`, `HeaderLayout`, `RowLayout`, the recorded `set` properties and sizes) stores whatever an export can use.
- [ ] Keep each cell's value next to its formatted text in that description, so an export writes numbers, not only strings (`t.data` holds the values today; the drawn texts sit in the cells). Request from the chartir design (2026-12-18): chartir reads a table as a node next to charts; its list of needs follows from the session "Tables in chartir with mpltablelayers" (`~/Git/chartbridge`).
- [ ] chartir's needs (proposal, not yet approved by the owner; design in `~/Git/chartbridge`, branch `claude/tables-design-2b3eb5`, `devdocs/design-tables.md` section 6, 2026-12-18). chartir reads a table as a Table node; layers are out of scope but must be claimed so they are not read as chart marks:
  - M1 one container per table with the table artist and all layer artists; its `__crawl__` returns a chartir Table (chartbridge imported inside it, optional).
  - M2 per body cell the drawn text and, where known, the format string (`formats`, Styler format), next to `t.data`.
  - M3 per drawn cell the resolved style as data (fill, edges, text colour, font size and family, weight, style, alignment, indent), one record that `Selection.set`, the Styler and the presets write into.
  - M4 spans as data (HeaderLayout spans, span texts) with their drawn rectangles.
  - M5 the `TableSpec` regions documented as stable (header, title, empty, label, body).
  - M6 the row level of each body row; indent unit em.
  - M7 column keys kept as given (holds today).
  - M8 footnotes as data: mark, text, cells.
  - M9 markup runs of each text (bold, italic, super/subscript, line breaks).
  - M10 a gid on the table artist, or `gid=` on `mtl.table`.
  - M11 linking cell axes and shapes to cells: out of scope for now.
  - M12 optional: a writer from a chartir Table back to an mpltablelayers Table.
  - M13 the 0.2 size record readable: each drawn row height and column width (points), font size, indent unit, table box in figure fractions, at the last draw.
  - M14 (2026-12-18, after the engine-and-verbs design) a verb log for `__crawl__`: per applied verb, in order, its name, its properties, `per`, and the cell positions it resolved to at the last draw (never keys). chartir would keep it as an optional list on the Table node, next to the resolved per-cell styles (M3, still the contract); M12 becomes a replay of verbs. Owner to decide.
- [ ] Candidates: HTML (pandas Styler or great_tables), Excel (openpyxl, merged cells for spans), Plotly `go.Table`/Dash (no multi-level headers), interactive grids (Dash AG Grid, Tabulator: data exploration, a different job). Model: busdayaxis, a small module per library on one shared core.

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers".

### Release
