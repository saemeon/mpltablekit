# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Generic alignment](#generic-alignment)
- [ ] [Image layer](#image-layer)
- [ ] [Base layers complete and composable](#base-layers-complete-and-composable)
## Todo
- [ ] [Under the hood docs page](#under-the-hood-docs-page)
- [ ] [Verb pattern decided](#verb-pattern-decided)
- [ ] [Set takes a function of the value](#set-takes-a-function-of-the-value)
- [ ] [Own-verb gallery example](#own-verb-gallery-example)
- [ ] [Engine import without matplotlib](#engine-import-without-matplotlib)
## Review
- [ ] [Set draws through layers](#set-draws-through-layers)
## Ideas
- Layout: the table layout runs twice per draw (the layout trigger, then matplotlib's `Table.draw`); it is 0.08 s of a 0.36 s draw on 50x20. Run it once per draw. From the content-layer proposal (2026-12-18).
- Styles: style sheets, a named set of defaults (cell look, header style, row style, layers such as rules) applied on top of the default cells, as matplotlib's style sheets; today `HeaderStyle`, `RowStyle`, `CellStyle` and presets such as `booktabs` cover parts of it. Later, after content layers: defaults could themselves become layers. Owner (2026-12-18): think about later.
- Layout: content-aware widths for data columns (header and body texts); today label columns fit their texts and the other columns share the rest equally. From a second outside review (Gemini, 2026-12-18).
- Layout: split a long table into side-by-side panels or several figures, repeating the header. From the same review.
- Cells: two lines in one cell (a value over a muted delta), and mixed bold and regular text. From the same review.
- Layers: `span` covers the texts below it; in PDF and SVG the covered texts stay in the file. Hide them instead. From the same review.
- Styler: read `Styler.bar` as `data_bars`, and `font-size` and borders through `set`; today they are left out with a warning. From the same review.
- Core: make the `Selection` methods from the verb functions by one mechanism, with real signatures (IDE completion, `help`), which a user verb can use too; replaces the 27 hand-written `(*args, **kwargs)` delegates in `grid.py`. Form open: direct method, or an accessor as pandas' `register_dataframe_accessor`. Owner (2026-12-18): maybe.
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
done when: the return rule is decided (done), the draft in `devdocs/architecture.md` is marked load-bearing
- [x] Owner (2026-12-18): likes the pattern.
- [x] Owner (2026-12-18): verbs return the selection, so they chain (`t.loc[...].shade().outline()`); the layers stay reachable through the table (registry, see "Base layers complete and composable").
- [x] Owner (2026-12-18): a plain verb returns the selection; an `add_*` verb returns what it adds (e.g. `add_axes` its Axes, `add_bracket` its layer).
- [ ] Mark the "Verb pattern" section in `devdocs/architecture.md` load-bearing once the base-layer design is approved (it fixes the registry).

#### Set takes a function of the value
done when: every property of `Selection.set` takes a callable, called once per cell with the cell's value; cells without a value follow one documented rule; tests and a gallery example
- [ ] Owner (2026-12-18): yes, generic in `set`, no new name. Today `set(color=lambda v: ...)` raises ValueError. Open: cells without a value (header, label, NaN): skip them as `map_cells`' `na_action="ignore"` (proposed), or call with None.

#### Base layers complete and composable
done when: the owner approved a design for the base-layer level, and it is built: atoms and collections that nest and combine, enough for every built-in verb and the own-verb example
- [ ] Owner (2026-12-18): the base-layer level must be complete, so the whole package stands on a powerful core: atomic elements and collections that can be combined again.
- [ ] Today (coordinator audit): atoms `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`; collection `LayerGroup`, which takes layers (so it nests) but copies their artists once at construction, has no `len`, iteration, indexing or adding, and no way to combine (`a | b`). Groups get ad hoc roles (`_DataBars.bars`, `.zero_lines`; `heat` sets `.mappable`). No public refit contract for artists that follow a resize. No registry of layers on the table (needed for chaining, see the return question).
- [x] Design proposal: `devdocs/design-base-layers.md` (verb toolkit worker, 2026-12-18). Options: A live group, labels, `Table.layers` registry (about 1 day, additive); B A plus a refit contract `Layer.update_positions()` called by the table, replacing the `on_layout` closures (+1 day; also closes the gap that a user verb needs the unlisted `table.backend.on_layout`); C B plus the return types (+1 to 1.5 days, hard cut: 15 example files and 7 test files keep a returned layer). Recommended: A+B as one item, then C in the same release.
- [x] Owner (2026-12-18): A+B as one step, then C.
- [x] A+B built (2026-12-18): live `LayerGroup` as a sequence with labels and `add`, `Layer.label`/`parent`/`update_positions()`, `Table.layers` registry. Not built: `Layer.zorder_band`, `set_zorder`.
- [ ] C: return types (plain verbs return the selection, `add_*` what they add), after the owner answers the three questions below.
- [ ] Q: `annotate` draws a separate arrow and text: keep it a plain verb (returns the selection) or rename it `add_annotation` (returns its layer)?
- [ ] Q: `Selection.layers` (the layers on these cells) in scope, besides `Table.layers`?
- [ ] Q: the colorbar of `heat` becomes `t.layers["heat"][-1].mappable`: accept, or a helper?

#### Generic alignment
done when: one function aligns table column edges (or row centres) to values in any coordinate system (an axis' data with numbers, dates or categories; another table's columns; the figure), `align_below` and `align_beside` are shorthands of it, and the default edges come from the axis instead of assuming categories at 0..n-1
- [ ] Owner (2026-12-18): yes, generic alignment. Today: `col_edges` as dates work on a date axis (checked 2026-12-18); without them the default is silently wrong on a date axis.

#### Image layer
done when: an `ImageLayer` single layer draws an image on the cells' box, follows resizes, and a gallery example shows images in cells
- [ ] Tried (coordinator, 2026-12-18): an `AxesImage` with `transform=selection.transform`, extent (0, 1, 0, 1), `clip_on=False`, added with `ax.add_image` and set above `FILL_ZORDER`, wrapped in `Layer`: works and follows resizes; 60 cells in 0.08 s against 0.20 s with `add_axes` plus `imshow`. Two traps the layer must hide: `Layer` does not add an `AxesImage(ax)` (it already has a figure), and an image's default z-order 0 lies under the cell fills (0.5), so it is invisible.

#### Under the hood docs page
done when: a docs page shows the five levels (engine, drawn table, bridge, base layers, verbs) as a diagram with one paragraph each, and how an own verb fits in; after base-layer step C, so it shows the final return types
- [ ] Owner (2026-12-18): the level diagram belongs in the docs.

#### Own-verb gallery example
done when: a gallery example writes a verb with `per=`, a callable property and a drawing-order band, using only public names
- [ ] After "Verb toolkit public". Owner (2026-12-18): yes, a gallery example on how to extend the package.

### Core design questions
Raised by the owner (2026-12-18) while reviewing the layer stack.

#### Set draws through layers
done when: a design proposal for content layers (option b: a layer in a cell tells the layout its size) is written and the owner decided whether `Selection.set` keeps changing the drawn table's own cells or draws everything as layers, with the drawn table as layout engine only
- [x] Proposal: `devdocs/design-content-layers.md` (2026-12-18). Options: A status quo; B1 a contract (`Layer.set_in_layout`, `get_required_width(renderer)`, `get_required_height(renderer, width)`; a content layer sizes its row and column), 2-3 days, default output unchanged; B2 B1 plus a `CellContent` layer on matplotlib's `offsetbox` packers (`HPacker`, `VPacker`) for two-line and icon-plus-text cells, +2 days; C everything as layers, 1.5-2 weeks, high risk. Measured on 50x20: plain draw 0.36 s; cell texts moved into layers 0.33 s, so speed is not the argument against C. Recommended: B1 now, B2 next, C later; `Selection.set` keeps changing the drawn table's own cells; style sheets wait for neither.
- [ ] Q: B1 now and B2 next, as recommended?
- [ ] Q: Does a content layer hide the cell text (proposed), or draw beside it with both counted?
- [ ] Q: `set(text=)` on a cell with a content layer: raise (proposed), or set the hidden text silently?
- [ ] Q: A new public band `CONTENT_ZORDER` (2.51) under `span`, with `TextLayer(in_layout=True)` there (proposed)?
- [ ] Q: `CellContent` on matplotlib's `offsetbox` (proposed), or a small packer of our own?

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
