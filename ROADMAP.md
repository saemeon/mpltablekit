# Roadmap
Tables for matplotlib, styled the way you select in pandas.

## In progress
## Todo
## Review
## Ideas
- Layers: `CellContent` has no public option for a box that fills its cell; `icons(align="edge")` uses three private methods for it (exceptions in `tests/test_verb_imports.py`).
- Layers: a `two_line` verb (a value over a muted line); a live cell-text piece in `CellContent` (with step C); `Selection.map` with a dict of cell properties as result, as `Styler.map` (left out by the owner for now).
- Core: shared scales: one `Normalize` plus colormap object shared by `heat`, `data_bars`, `icons`, `cell_bar` and across tables, with one legend or colorbar. Coordinator idea (2026-12-18), owner sees the direction as right.
- Core: placement inside a cell: a sub-box of a selection (`loc`, `size`, `pad`) that every layer can use, e.g. `sel.subbox("right", width=12)`, for badges in a corner, icon beside text, image plus text. Coordinator idea (2026-12-18).
- Core: tables that share a layout (column widths or row heights) and stay in sync, e.g. a summary table above a detail table. Coordinator idea (2026-12-18).
- Core: wrap or shorten long text in a fixed-width column (`wrap=True`, or an ellipsis at a maximum width); matplotlib's own `Text(wrap=True)` wraps at the figure edge, not at the cell. From the same review.
- Creative worker: own verbs with `per=` repeat "group if several, else label the one layer"; a public helper (e.g. `LayerGroup.of(selection, layers, label)`) or always a group.
- Creative worker: split a header selection into one part per header label (adjacent groups are one block today); a new `per=` value needs the owner's yes (architecture rule).
- Creative worker: shape details (ribbon folds, teeth, wobble) scale with the box; a way to give vertex offsets in points (e.g. `PathLayer(..., offsets=)` or a documented `ScaledTranslation` recipe).
- Design tables: `data_bars` beside the number (or from another column); with a diverging scale the zero line crosses the text.
- Docs: a sphinx-gallery mini-gallery (`.. minigallery::`, backreferences) next to each verb and layer in the API reference. From the same review.
- Frame (frame worker): subtitle (great_tables `tab_header(subtitle=)`); table number ("Table 1:"); caption below; hanging indent for wrapped footnotes; wrapped frame texts need two `tight_layout` passes (one pass measures the pre-layout width), so `set_title` wraps only with `wrap=True`.
- Layout: the table layout runs twice per draw (the layout trigger, then matplotlib's `Table.draw`); it is 0.08 s of a 0.36 s draw on 50x20. Run it once per draw. From the content-layer proposal (2026-12-18).
- Layout: split a long table into side-by-side panels or several figures, repeating the header. From the same review.
- Looks: more themes (gtExtras has 8), then a public `Theme` and `register_theme` once a second theme exists (owner-approved wait), growing into style sheets (a named set of defaults, as matplotlib's).
- Tests: a CI job on the oldest (3.10.0) and the newest matplotlib; CI uses the locked 3.10.8 only, and 3.11 had a bug it did not see (log 2026-12-21).
- Survey: rotated header labels that grow their row (`set(rotation=90)` needs a manual height today). M.
- Survey: more cell charts as `Table.plot` painters: `cell_donut`, `cell_rating`, `cell_dumbbell`, `cell_interval`, `cell_hist`; a `reference=` line or band option on the `cell_*` painters. S each.

## Topics

### From DataFrame to polished table
Owner (2026-12-18): one short path from a plain DataFrame to a finished-looking table. Based on the gaps of the design tables and the survey; the steps below are the owner's "do 1-6".

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtk.booktabs`, `mtk.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name then: mpltablelayers (now mpltablekit), tagline "Tables for matplotlib, built from layers".

### Release
- [ ] Move the packages that use `mpltablelayers` to `mpltablekit` right after 0.3.0. The old project is deleted from PyPI (2026-12-21), so their dependency no longer resolves; only an existing lock file still installs it.
