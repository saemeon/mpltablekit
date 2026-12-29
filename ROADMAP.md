# Roadmap
Tables for matplotlib, styled the way you select in pandas.

## In progress
## Todo
- Cell padding on each side: `set(pad_left=, pad_right=, pad_top=, pad_bottom=)` in em, beside `pad`, which stays the same on both sides. A row grows to fit. Owner wants it (2026-12-29); the names wait for a yes.
- Two looks in one cell text, as a list of parts, `[("Note:", {"fontweight": "bold"}), " In per cent"]`. Owner (2026-12-29): solve it generically. mplfigurekit has such a text in work; whether cells can use it is asked there.
- Update `uv.lock` when mplfigurekit 0.2 is on PyPI; until then `uv run` and CI cannot resolve.
## Review
## Ideas
- Layers: `CellContent` has no public option for a box that fills its cell; `icons(align="edge")` uses three private methods for it (exceptions in `tests/test_verb_imports.py`).
- Layers: a live cell-text piece in `CellContent` (with step C); `Selection.map` with a dict of cell properties as result, as `Styler.map` (left out by the owner for now).
- Core: the shared colour scale (`cmap` and `norm`) for `cell_bar` and the highlights too; bars and icons that follow a later change of the norm.
- Core: tables that share a layout (column widths or row heights) and stay in sync, e.g. a summary table above a detail table. Coordinator idea (2026-12-18).
- Creative worker: own verbs with `per=` repeat "group if several, else label the one layer"; a public helper (e.g. `LayerGroup.of(selection, layers, label)`) or always a group.
- Creative worker: split a header selection into one part per header label (adjacent groups are one block today); a new `per=` value needs the owner's yes (architecture rule).
- Creative worker: shape details (ribbon folds, teeth, wobble) scale with the box; a way to give vertex offsets in points (e.g. `PathLayer(..., offsets=)` or a documented `ScaledTranslation` recipe).
- Design tables: `data_bars` from the values of another column; with a diverging scale under the number, the zero line crosses the text (`in_layout=True` avoids it).
- Frame (frame worker): table number ("Table 1:"; write it in the title); hanging indent for wrapped footnotes and a rule above them (mplfigurekit has both; the list is then several texts, so `layer.notes` changes); wrapped frame texts need two `tight_layout` passes (one pass measures the pre-layout width), so `set_title` wraps only with `wrap=True`.
- Layout: the table layout runs twice per draw (the layout trigger, then matplotlib's `Table.draw`); it is 0.08 s of a 0.36 s draw on 50x20. Run it once per draw. From the content-layer proposal (2026-12-18).
- Layout: split a long table into side-by-side panels or several figures, repeating the header. From the same review.
- Looks: more themes than "report", "minimal" and "striped" (gtExtras has 8), growing into style sheets (a named set of defaults, as matplotlib's). `Theme` and `register_theme` are public.
- Survey: a `reference=` line or band option on every `cell_*` painter (`cell_interval` has a line). S.

## Topics

### From DataFrame to polished table
Owner (2026-12-18): one short path from a plain DataFrame to a finished-looking table. Based on the gaps of the design tables and the survey; the steps below are the owner's "do 1-6".

### First release (0.1)
Goal (owner, 2026-12-18): a first release as fast as possible; minor releases may still break the API. The general-purpose table pieces live here. Decided: a table object built in steps, with `make_table` as a thin wrapper; keep the matplotlib, blume and plottable back ends; 0.1 holds all modules below. The gallery gets one section per module, each showing several configurations and use cases. Interface (owner, 2026-12-18): flat, everything public at the top level with clean names (e.g. `mtk.booktabs`, `mtk.expand_periods`), for discoverability; modules stay internal; the end goal, refactoring towards it is allowed. Design: `devdocs/design-table-object.md` (approved 2026-12-18); layers: `devdocs/brainstorm-layers.md` (accepted 2026-12-18). Name then: mpltablelayers (now mpltablekit), tagline "Tables for matplotlib, built from layers".
