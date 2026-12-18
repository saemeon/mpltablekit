# Roadmap
Styled overlay layers (span cells, shading, multi-level headers) for matplotlib, blume and plottable tables.

## In progress
- [ ] [Fewer gallery examples](#fewer-gallery-examples)
## Todo
- [ ] [Explicit row structure](#explicit-row-structure)
- [ ] [Under the hood docs page](#under-the-hood-docs-page)
- [ ] [Own-verb gallery example](#own-verb-gallery-example)
## Review
- [ ] [Set draws through layers](#set-draws-through-layers)
## Ideas
- Bug (gallery worker, 2026-12-18, on main): a `span` over a header cell draws its label in black, normal weight, losing the header's text style; the span text should take the covered header cell's text properties. Needs a regression test.
- Themes: public `Theme` and `register_theme` once a second theme exists (owner-approved wait). The report theme writes integer years as "2,024"; a year rule or `formats=` (theme worker, known limit).
- Frame (frame worker): subtitle (great_tables `tab_header(subtitle=)`); table number ("Table 1:"); caption below; hanging indent for wrapped footnotes; wrapped frame texts need two `tight_layout` passes (one pass measures the pre-layout width), so `set_title` wraps only with `wrap=True`.
- Column widths with auto font size still share equally (the font shrinks); applying the content rule there changes every auto-font table whose texts do not fit at the base size (widths worker).
- Gallery `selections/plot_7_text_shortcuts` shows "-7.5" with a hyphen; use `fmt_number(1, sign=True)` there. Later: `icons` with a category mapping once content layers exist (ratings worker).
- Design tables (`examples/design/`, rules in `devdocs/table-design-guidelines.md`, 2026-12-18): column widths: a column whose text needs more than its equal share widens the table past its box, matplotlib then shrinks every column and texts overlap with no warning; give each column what it needs, share the rest, warn when it does not fit. Same as the survey's data-column widths idea.
- Design tables: decimal alignment, `ha="decimal"` or a verb that offsets each text by its measured width after the decimal point; the regression example pads with font-tuned thin spaces today. Same as the survey's idea.
- Design tables: `na_rep=` on `mtl.table` (pandas Styler's name) for one defined missing-value symbol.
- Design tables: formats per row (a unit and precision per KPI row); check whether `set(text=callable)` covers it now that `set` takes functions.
- Design tables: alignment by data type as default (numbers right, text left, header like its column); every example sets it by hand.
- Design tables: honour `rcParams["axes.unicode_minus"]` in `formats` (true minus), as matplotlib does for tick labels.
- Design tables: draw the index name in the corner header cell.
- Design tables: wrap notes and footnotes at the table width (a long note shrinks the table through `tight_layout`).
- Design tables: `data_bars` beside the number (or from another column); with a diverging scale the zero line crosses the text.
- Design tables: `icons` with a mapping for categories (text status), not only numeric thresholds.
- Design tables: estimate over standard error rows: a documented recipe, later content layers B2.
- Survey (`devdocs/survey-table-libraries.md`, 2026-12-18): automatic text contrast on filled cells (a verb that reads the fill under each cell; plottable has `autoset_fontcolors`). S-M.
- Survey: whole-table themes (gtExtras has 8), first as theme functions in the gallery, then the style-sheet object. M.
- Survey: content-aware widths for data columns, and rotated header labels that grow their row (`set(rotation=90)` needs a manual height today). M.
- Survey: more cell charts as `Table.plot` painters: `cell_donut`, `cell_rating`, `cell_dumbbell`, `cell_interval`, `cell_hist`; a `reference=` line or band option on the `cell_*` painters. S each.
- Survey: decimal alignment ("(0.051)" against "0.412"); also met by the design-tables worker. S-M.
- Survey: `highlight_quantile`; circle-cropped images; document `set(url=...)` (reaches SVG). S each.
- Creative worker: `sketch_params` given through `**props` fails at draw time (matplotlib takes the tuple as `scale`); unpack a tuple in `Layer` placement, or document `plt.rc_context({"path.sketch": ...})`.
- Creative worker: own verbs with `per=` repeat "group if several, else label the one layer"; a public helper (e.g. `LayerGroup.of(selection, layers, label)`) or always a group.
- Creative worker: a verb built from other verbs finds their layer by `sel.layers[label][-1]`; name this the composition idiom in the verb pattern, or let verbs take `label=`.
- Creative worker: split a header selection into one part per header label (adjacent groups are one block today); a new `per=` value needs the owner's yes (architecture rule).
- Creative worker: shape details (ribbon folds, teeth, wobble) scale with the box; a way to give vertex offsets in points (e.g. `PathLayer(..., offsets=)` or a documented `ScaledTranslation` recipe).
- Creative worker: `map_cells(..., data=other_frame)` to map a second, aligned frame (the dates in the rain calendar).
- Creative worker: `outline(color=...)` fills the box, since `color` sets the face; read `color` as the edge colour in `outline`, or document it.
- Creative worker: `t.body` for the body cells (the engine has the selector; `t.loc[:, :]` stands in).
- Gallery: examples still write `_ = sel.set(...)` and `_ = sel.add_*(...)`; `set` returns the selection, so the `_ =` before `set` can go. From the step-C worker.
- Core: shared scales: one `Normalize` plus colormap object shared by `heat`, `data_bars`, `icons`, `cell_bar` and across tables, with one legend or colorbar. Coordinator idea (2026-12-18), owner sees the direction as right.
- Core: placement inside a cell: a sub-box of a selection (`loc`, `size`, `pad`) that every layer can use, e.g. `sel.subbox("right", width=12)`, for badges in a corner, icon beside text, image plus text. Coordinator idea (2026-12-18).
- Core: tables that share a layout (column widths or row heights) and stay in sync, e.g. a summary table above a detail table. Coordinator idea (2026-12-18).
- Outputs: chartir's M14 (log of applied verbs) deferred to the table outputs design; `Table.layers` with labels may cover most of it. Owner (2026-12-18).
- Engine: importing `Cells` and `TableSpec` without matplotlib (lazy `__init__` or a separate package). Owner (2026-12-18): parked, kept as it is, because matplotlib is a dependency everywhere anyway; the house package keeps its lazy-import exception.
- Layers: `ImageLayer` and `images` always centre the image; a `loc=` option as `icons` has would put a flag beside a text in the same cell. Cell texts draw over images (the example hides a column's text with `formats`). From the image-layer worker.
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

## Topics

### From DataFrame to polished table
Owner (2026-12-18): one short path from a plain DataFrame to a finished-looking table. Based on the gaps of the design tables and the survey; the steps below are the owner's "do 1-6".

#### Explicit row structure
done when: on a plain index, `t.rows[...].indent(steps=1)` indents labels and `t.rows[...].insert_title("Revenue")` adds a title row above the first selected row; both write the same row layout as the MultiIndex route, which stays; the income statement example uses a plain index
- [ ] Owner (2026-12-18): structure encoded in the data (None parents, "_" markers, title levels) is hard; a plain row label plus verbs should do. `insert_title` is the main verb, since a group name is usually not a row of its own; `as_title()` for an already empty row only, or dropped.
- [ ] Owner (2026-12-18): plan first, not sure yet how to model it. Planning session writes `devdocs/design-row-structure.md` (options, worked examples, recommendation, questions).
- [x] Plan written (`devdocs/design-row-structure.md`, recommends verbs). Owner answered: inserts only before styling; `insert_*` returns the new title row; `indent` counts relative steps.
- [ ] Q: model (verbs, verbs now + group column later, row spec in `table()`, MultiIndex builder)? Owner: discuss later. Then questions 5-8 of the plan.
- [ ] Before the gallery cleanup.

#### Fewer gallery examples
done when: the gallery shows the same features in about 35 examples instead of 68, each section opens with one rich example; owner approved the plan first
- [x] Owner (2026-12-18): too many examples; show as much with fewer. Plan approved 2026-12-18.
- [ ] Plan (68 -> about 35; each section opens with one rich example; no feature loses its example): Tables 6->3 (first table; formats + mathtext + number formats; sizes and small multiples); Selections 8->3 (selectors and keys; `set` with functions and shortcuts; conditions and levels); Headers 5->3 (presets + options; periods + column types; coloured groups); Rows 5->3 (presets + zebra + custom style; row MultiIndex; title rows); Layers 15->6 (basics; heat + highlights; bars/icons/ratings/status; footnotes + brackets; images; own layers; matrices and calendars move to showcases); Charts in cells 4->2 (sparklines + bars; axes over span + win/loss); Alignment + chart links 8->4; Back ends + Styler 3->2; Showcases 14->9 (best design, creative and matrix tables).
- [ ] Owner (2026-12-18): start now; the rows section is updated again once row structure is decided.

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
- [x] Owner (2026-12-18): B1 now, B2 next; C (everything as layers) later.
- [x] Owner: a content layer hides the cell text.
- [x] Owner: `set(text=)` on a cell with a content layer raises.
- [x] Owner: new public band `CONTENT_ZORDER` (2.51) under `span`.
- [x] Owner: `CellContent` on matplotlib's `offsetbox` packers.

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
- [ ] Q: Rename the package before 0.3.0? "Layers" describes its start (overlays on existing tables); it is now a table library (selection engine, verbs, formatters, frame, themes). A rename is cheapest while alpha and before chartir depends on it.
  - options: keep `mpltablelayers` | `mpltables` | `mpllayertable` | `mpltablekit` | `tablefig` | other
  - proposed: decide before 0.3.0; free on PyPI (2026-12-18): mpltables, tablefig, figtable, mpltab. Taken or near-taken: mpl-table, matplotlib-table (PyPI may refuse names too close to them, e.g. mpltable).
