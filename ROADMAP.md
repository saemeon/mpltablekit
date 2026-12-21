# Roadmap
Tables for matplotlib, styled the way you select in pandas.

## In progress
## Todo
## Review
## Ideas
- Layers: `CellContent` has no public option for a box that fills its cell; `icons(align="edge")` uses three private methods for it (exceptions in `tests/test_verb_imports.py`).
- Layers: a `two_line` verb (a value over a muted line); a live cell-text piece in `CellContent` (with step C); `Selection.map` with a dict of cell properties as result, as `Styler.map` (left out by the owner for now).
- Backends: blume's label pad is `fontsize * 0.7` used as pixels, so it changes with dpi (about 0.5 em at 100 dpi). From the label-pad worker.
- Column widths with auto font size still share equally (the font shrinks); applying the content rule there changes every auto-font table whose texts do not fit at the base size (widths worker).
- Core: shared scales: one `Normalize` plus colormap object shared by `heat`, `data_bars`, `icons`, `cell_bar` and across tables, with one legend or colorbar. Coordinator idea (2026-12-18), owner sees the direction as right.
- Core: placement inside a cell: a sub-box of a selection (`loc`, `size`, `pad`) that every layer can use, e.g. `sel.subbox("right", width=12)`, for badges in a corner, icon beside text, image plus text. Coordinator idea (2026-12-18).
- Core: tables that share a layout (column widths or row heights) and stay in sync, e.g. a summary table above a detail table. Coordinator idea (2026-12-18).
- Core: wrap or shorten long text in a fixed-width column (`wrap=True`, or an ellipsis at a maximum width); matplotlib's own `Text(wrap=True)` wraps at the figure edge, not at the cell. From the same review.
- Creative worker: `sketch_params` given through `**props` fails at draw time (matplotlib takes the tuple as `scale`); unpack a tuple in `Layer` placement, or document `plt.rc_context({"path.sketch": ...})`.
- Creative worker: own verbs with `per=` repeat "group if several, else label the one layer"; a public helper (e.g. `LayerGroup.of(selection, layers, label)`) or always a group.
- Creative worker: split a header selection into one part per header label (adjacent groups are one block today); a new `per=` value needs the owner's yes (architecture rule).
- Creative worker: shape details (ribbon folds, teeth, wobble) scale with the box; a way to give vertex offsets in points (e.g. `PathLayer(..., offsets=)` or a documented `ScaledTranslation` recipe).
- Design tables: `data_bars` beside the number (or from another column); with a diverging scale the zero line crosses the text.
- Docs: a sphinx-gallery mini-gallery (`.. minigallery::`, backreferences) next to each verb and layer in the API reference. From the same review.
- Frame (frame worker): subtitle (great_tables `tab_header(subtitle=)`); table number ("Table 1:"); caption below; hanging indent for wrapped footnotes; wrapped frame texts need two `tight_layout` passes (one pass measures the pre-layout width), so `set_title` wraps only with `wrap=True`.
- Layers: an outline on the outer edge of the table lies half outside it and looks thinner there (e.g. `cells/plot_2_heat_and_highlights`); an inward offset of half the line width on outer edges would even it out. From the coordinator, merging the outlines worker.
- Layers: `square=True` (selection transform, `PatchLayer`) uses the longer side; an option for the shorter side would keep a circle inside a wide cell. From the gallery worker.
- Layout: the table layout runs twice per draw (the layout trigger, then matplotlib's `Table.draw`); it is 0.08 s of a 0.36 s draw on 50x20. Run it once per draw. From the content-layer proposal (2026-12-18).
- Layout: split a long table into side-by-side panels or several figures, repeating the header. From the same review.
- Looks: more themes (gtExtras has 8), then a public `Theme` and `register_theme` once a second theme exists (owner-approved wait), growing into style sheets (a named set of defaults, as matplotlib's).
- Survey: rotated header labels that grow their row (`set(rotation=90)` needs a manual height today). M.
- Survey: more cell charts as `Table.plot` painters: `cell_donut`, `cell_rating`, `cell_dumbbell`, `cell_interval`, `cell_hist`; a `reference=` line or band option on the `cell_*` painters. S each.

## Topics

### From DataFrame to polished table
Owner (2026-12-18): one short path from a plain DataFrame to a finished-looking table. Based on the gaps of the design tables and the survey; the steps below are the owner's "do 1-6".

### Other table outputs
After 0.2 (owner, 2026-12-18). Besides the matplotlib figure, export a table to other tools; the house-package exporter comes first.

#### Table outputs design
done when: a design note in `devdocs/` names the targets, what each export covers, and the internal description of the table they read; approved by the owner
- [ ] Outputs: chartir's M14 (log of applied verbs) deferred to the table outputs design; `Table.layers` with labels may cover most of it. Owner (2026-12-18).
- [ ] Split (owner, 2026-12-19): mpltablekit owns a public, versioned description of the table; the writers (HTML, Excel, Plotly `go.Table`, chartir Table node) live in mplbridge. mpltablekit offers optional `Table.to_...()` methods that import mplbridge lazily, installed with an extra (`mpltablekit[export]`); without it they raise naming the extra. The core never imports mplbridge.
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
  - M10 a gid on the table artist, or `gid=` on `mtk.table`.
  - M11 linking cell axes and shapes to cells: out of scope for now.
  - M12 optional: a writer from a chartir Table back to an mpltablekit Table.
  - M13 the 0.2 size record readable: each drawn row height and column width (points), font size, indent unit, table box in figure fractions, at the last draw.
  - M14 (2026-12-18, after the engine-and-verbs design) a verb log for `__crawl__`: per applied verb, in order, its name, its properties, `per`, and the cell positions it resolved to at the last draw (never keys). chartir would keep it as an optional list on the Table node, next to the resolved per-cell styles (M3, still the contract); M12 becomes a replay of verbs. Owner to decide.
- [ ] Candidates: HTML (pandas Styler or great_tables), Excel (openpyxl, merged cells for spans), Plotly `go.Table`/Dash (no multi-level headers), interactive grids (Dash AG Grid, Tabulator: data exploration, a different job). Model: busdayaxis, a small module per library on one shared core.

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtk.booktabs`, `mtk.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name then: mpltablelayers (now mpltablekit), tagline "Tables for matplotlib, built from layers".

### Release
- [ ] Publish 0.3.0 (owner): push, then the GitHub release `v0.3.0`, which uploads to PyPI. The changelog section is dated 2026-12-21; change the date if the release is later.
- [ ] Move the packages that use `mpltablelayers` to `mpltablekit` right after 0.3.0. The old project is deleted from PyPI (2026-12-21), so their dependency no longer resolves; only an existing lock file still installs it.
