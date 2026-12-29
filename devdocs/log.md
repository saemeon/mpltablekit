# Log

Append-only. Format: `## [YYYY-MM-DD] decision|done|finding|revisit | title`.

## [2026-12-18] decision | Migrate to the owner's repo conventions
Labels: `hub: toolkit`, `kind: library`, `stage: alpha`, `naming reference: matplotlib` (owner, via the matplotlib coordinator session). Alpha because the README and the publish workflow plan a PyPI release, but nothing is released yet.
- CLAUDE.md rewritten from 113 to 20 lines. Gallery rules moved to `devdocs/architecture.md`; API gotchas moved to `devdocs/memory.md`. Text copied from busdayaxis (`bushours`, `weekmask`, `holidays`, `set_xscale` "Core code" rule) dropped as stale: it does not apply to this package.
- Added ROADMAP.md, `devdocs/`, `.claude/settings.json` (auto memory off), `MANIFEST.in` (keeps CLAUDE.md, ROADMAP.md, `devdocs/` and `.claude/` out of the sdist).
- No file deleted. No auto memory existed.

## [2026-12-18] decision | Python 3.10 floor and dependency groups
`interceptor-registry` 0.0.2 needs Python 3.10 or later, so uv could not resolve `requires-python >=3.9`, and `uv.lock` had no entry for it. CI ran `uv sync --group test` and `--group dev`, but only optional extras existed. Changed: `requires-python >=3.10`, ruff target `py310`, CI matrix without 3.9, extras `test`/`doc`/`dev` moved to `[dependency-groups]` in the pytemplate shape (`dev` includes `test` and `doc`, so `uv run` gets pytest by default), relocked. CONTRIBUTING.md updated to `uv sync`.

## [2026-12-18] finding | Baseline checks at migration
- `uv run pytest -q`: 53 passed, 1 failed (`test_cell_ellipse_tracks_anchor`). Same result on Python 3.14.7 / matplotlib 3.10.8 / pandas 3.0.1 (locked) and on Python 3.13.15 / matplotlib 3.11.2 / pandas 3.1.2 (ad hoc), so the failure does not depend on these versions.
- `mkdocs build --strict` aborts: mkdocs-gallery wants `examples/README.md` or `.txt`; the repo has `README.rst`. The docs URL returns 404.
- ruff: 4 check errors and 5 files to reformat, the same before and after the migration (ruff 0.9.0 and 0.15.6).

## [2026-12-18] decision | Scope of the first release
Owner, in the matplotlib coordinator session. mpltablelayers holds the general-purpose table pieces. API: a table object built in steps, with `make_table` as a thin wrapper (option not taken: one `make_table` with many parameters). Back ends: keep matplotlib, blume and plottable (option not taken: matplotlib only). 0.1 holds placement, headers, row labels, layers, charts in cells, alignment with an axes and the Styler reader. The gallery gets one section per module with several configurations.

## [2026-12-18] finding | State of the reference repos
This repo has real spanning header cells (`resolve_header_spans`, `add_hierarchical_header`) and annotations. blume and mpl_table have no spans, MultiIndex, charts in cells or alignment; blume keeps headers outside the data indices (row -1).

## [2026-12-18] finding | Design note for the table object, and interceptor-registry on PyPI
Draft in `devdocs/design-table-object.md`: a pure `TableSpec` from the DataFrame or Styler, back ends (matplotlib and blume share one; plottable wrapped), and a `Table` object with `.loc`/`.iloc`/`.cells` selections; header and row styles as presets. Four open questions in ROADMAP.md. Finding: PyPI has interceptor-registry only up to 0.0.2 (`uv` refuses `>=0.2`), although its repo's CLAUDE.md says v0.2.0 shipped; its git tags end at v0.0.2.

## [2026-12-18] decision | Design direction and fast first release
Owner: the direction of `devdocs/design-table-object.md` is approved. Priority: a first release as fast as possible; minor releases may break the API. Placement by named regions and three selectors `.loc` (data labels), `.iloc` (data positions), `.cells` (drawn positions) (options not taken: matplotlib's shifted ints; blume's row -1). plottable: wrap only in 0.1 (option not taken: build plottable tables from our model). interceptor-registry: release v0.2.0 first and depend on it (option not taken: stay on 0.0.2). Period and datetime header expanders move here as generic helpers. Row indent: open (em proposed).

## [2026-12-18] decision | Row indent in em
Owner: the indent per row level is a multiple of the font size (em), as LaTeX tables (`\hspace{1em}`) and CSS do (options not taken: points; leading spaces).

## [2026-12-18] done | Design note for the table object
`devdocs/design-table-object.md` approved by the owner, with five decisions (placement by regions and `.loc`/`.iloc`/`.cells`, plottable wrap only in 0.1, interceptor-registry v0.2.0 first, generic Period/datetime/interval header expanders, indent in em). The module items of "First release (0.1)" follow it.

## [2026-12-18] decision | Flat public interface
Owner: everything public is reachable from the top level with clean names (e.g. `mtl.booktabs`, `mtl.expand_periods`), not through module paths, for discoverability. It is the end goal; refactoring towards it later is allowed. Workers' requests for module exports (`from . import grid`) are mapped to flat names at merge.


## [2026-12-18] done | Failing ellipse anchor test
Cause: `CellEllipse.__init__` did not call `update_bounds`. The ellipse kept its placeholder bounds (centre (0, 0), 1 x 1) until a cell interceptor fired. A table moves its cells only at draw time, so an ellipse added to an already drawn table had wrong bounds until the next draw or a manual cell move. The drawn output was correct, because the table repositions its cells before the figure draws the ellipse; `get_center()` and `xycoords=ellipse` before a draw were wrong.
- Code fix: `__init__` now calls `update_bounds()` after it registers the interceptors.
- The test was also wrong: it expected the centre to move by half the shift (+0.05). The region is one cell, so `set_x` moves both edges by 0.1 and the centre by 0.1. Hand calculation: cell (1, 0) spans x in [0, 0.5], centre 0.25 before, 0.35 after. The test now asserts 0.35.
- Regression test `test_cell_ellipse_bounds_set_on_construction` (centre x 0.25, width 0.5 + 2 * 0.1 = 0.7): fails on the old code (`0 == 0.25`), passes on the new code. `uv run pytest -q`: 55 passed, 0 failed.

## [2026-12-18] decision | Layout core with elements that ride on it
Owner: the core keeps where each selection sits, live through one layout hook per table, and exposes it as a transform (`Selection.transform`); every element is a plain matplotlib artist in that transform, so elements stay small and users add their own with matplotlib alone. Written as section 0 of `devdocs/design-table-object.md`; new ROADMAP item "Layout core".

## [2026-12-18] decision | Layers for 0.1, z-order, name
Owner, on `devdocs/brainstorm-layers.md`: the plan is accepted: five base layers (`PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`) plus a per-cell `map`; in 0.1 shade, span, shapes via `add_patch`, rules, axes over a span of cells, per-cell plots, heat colouring and a note below the table; data bars, icon sets, brackets, connectors to a chart and badges later. The matplotlib back end draws the cell fills itself as a back layer, so layers can sit between fill and text (option not taken: require transparent cells). `Selection.annotate(text, ...)` follows matplotlib; shapes go through `add_patch`. Name kept: mpltablelayers, tagline "Tables for matplotlib, built from layers" (options not taken: mpltables, tablelayers; all free on PyPI, 2026-12-18).

## [2026-12-18] done | Pure parts of placement, headers, row labels and Styler merged
In-scope files of six worker branches copied into main (uncommitted): `_spec.py`, `grid.py`, `headers.py`, `periods.py`, `rows.py`, `styler.py` with their tests; the ellipse fix; the strict docs build (blume and plottable in the `doc` group, `docs/hooks/ast_compat.py`, `examples/README.md`). Flat exports added to `__init__.py` with provisional names (`expand_periods`, `breaks_frequency`, `plain_header`, `indented_rows`, `title_rows`, `label_columns`, `parse_period`, ...). Checks: `uv run pytest -q` 240 passed; `uv run prek run --files` on the merged files passes; `uv run mkdocs build --strict` builds with no WARNING or ERROR. `table.py` got a format-only change from a lint run (import order, line breaks); it stays until "Clean lint".

## [2026-12-18] decision | No dependency on interceptor-registry
Owner: replace interceptor-registry with a small private hook (option not taken: keep the package; reverses the earlier decision to release its v0.2.0 first). Reason: with the layout core, the table needs one hook after its cells are placed, not interceptors per cell; the package is about 1040 lines, mostly async, generator and context-manager support we do not use. Built tables override `_update_positions` in a `Table` subclass; wrapped tables get one instance hook from `_hooks.py`. Part of the ROADMAP item "Layout core".

## [2026-12-18] done | Strict docs build
`uv run mkdocs build --strict` builds with no WARNING or ERROR (Python 3.14.7, mkdocs 1.6.1, mkdocs-gallery 0.10.4), checked by the coordinator in the worker's worktree and again after the merge (commit 073a77b). Changes: `examples/README.rst` renamed to `.md` (mkdocs-gallery needs `.md` or `.txt`); blume and plottable in the `doc` group, so their examples build; `docs/hooks/ast_compat.py` restores `ast.Str` on Python 3.14 for mkdocs-gallery.

## [2026-12-18] decision | MIT licence
Owner: mpltablelayers is MIT-licensed (was BSD-3-Clause), as interceptor-registry is. Changed: `LICENSE`, `license = "MIT"` in `pyproject.toml`, the header of `__init__.py`. Nothing was released under the old licence.

## [2026-12-18] decision | Sphinx instead of mkdocs
Owner: the docs move from mkdocs with mkdocs-gallery to Sphinx with sphinx-gallery (option not taken: keep mkdocs for the first release). Reason: mkdocs-gallery's last release is 0.10.4 (2024-09-30; no push to its repo since; it breaks on Python 3.14 without our `ast_compat` hook), mkdocs' last is 1.6.1 (2024-08-30); sphinx-gallery 0.22.1 is from 2026-09-18 (PyPI, checked 2026-12-18). The docs worker does the switch together with the first gallery.


## [2026-12-18] done | Layout core (first slice)
`table(data, ax=None, **kwargs)` draws a DataFrame (header from the columns, one label column from the index, plain text) with the matplotlib back end and returns a `Table` (`.loc`, `.iloc`, `.cells`, `.header`, `.labels`). A bound `Selection` has `transform` (`BboxTransformTo` on a `TransformedBbox` of a live Bbox in the table's axes coordinates), `get_window_extent(renderer)`, `__call__(renderer)` and `values`. One hook per table updates every live Bbox after `_update_positions`; equal selections share one Bbox, held weakly. Cell fills are drawn by a back-end artist at zorder 0.5, edges and texts by the table at 2.5, so a patch (1) or line (2) without a zorder sits between them. `SpanCell` and `CellEllipse` use the same hook (`_hooks.py`); interceptor-registry is gone from `pyproject.toml` and `uv.lock`.
- Confirmed by the coordinator (2026-12-18): `Selection.values` is a list aligned with `positions`, None outside the body; `Backend` and `MatplotlibBackend` stay private (`_backend.py`); the z-order bands and the layout-trigger artist.
- Not yet reviewed: the live Bbox is in the artist's coordinates, so the transform follows a figure resize without a new layout, and the protocol has `bounds` in those coordinates plus `get_transform` and `layout` (the design note's `bounds(..., renderer)` gave display coordinates).
- Three old tests moved a cell with `set_x` and read the span without a draw; that only worked with per-cell interceptors, and `_update_positions` resets a manual `set_x`. They now change column widths, draw, and check the span.
- Checks: `uv run pytest -q` 258 passed; every new test seen failing once on broken input (hook off, frozen transform, fills off, fill zorder above patches, texts empty, wrong union, no layout in `get_window_extent`, values None); the 13 old gallery PNGs are pixel-identical to 073a77b; `uv run mkdocs build --strict` no WARNING or ERROR.
Behaviour change: a manual `cell.set_x()` without a later layout no longer moves a `SpanCell` or `CellEllipse`; they follow at the next layout (draw, `get_window_extent`, tight layout), which also resets a manual `set_x`. Checked by the coordinator after the merge: `uv run pytest -q` 258 passed; `uv run mkdocs build --strict` no WARNING or ERROR; `uv lock --check` passes; lint on the merged files passes.

## [2026-12-18] decision | Layers API names and units
Coordinator, on the layers worker's questions (owner may rename before 0.1): layer functions live in `layers.py` and take the selection first (`mtl.shade(sel, ...)`); `Selection.shade/span/add_patch/annotate/rule/heat` and `Table.add_note` are one-line delegates with a lazy import, so `grid.py` imports no matplotlib. The per-cell form is `map_cells`, not `map`, so it does not shadow the builtin. `pad` is in points for every new layer; `CellEllipse.padding` stays in table units. Every layer object has `.artists` and `.remove()`.

## [2026-12-18] done | Docs on Sphinx with a first gallery
Merged the docs worker's branch: Sphinx with sphinx-gallery, pydata-sphinx-theme, myst-parser and numpydoc; mkdocs, its config and the `ast_compat` hook removed. Gallery sections: layout core, headers, rows, Styler, layers, integrations (examples moved into section folders); a "What is supported" page; `.github/workflows/docs.yml` builds strictly and deploys to GitHub Pages on push to main (needs Pages source "GitHub Actions" in the repo settings). Old mkdocs output moved to `tmp/` (now gitignored). Checked by the coordinator on main: `uv run sphinx-build -W --keep-going -b html docs docs/_build/html` exit 0, 0 warnings, 18 of 18 examples executed; `uv run pytest -q` 258 passed; `examples/run_all.py` exit 0; lint on the changed files passes.

## [2026-12-18] decision | Header and row style API
Coordinator, on the header/row worker's questions (owner may rename before 0.1): `table(data, ax=None, *, header=None, header_layout=None, rows=None, **kwargs)`; style and layout stay two values; with a style and no layout, `HeaderLayout.from_columns(columns, expand=expand_auto)`. Glue in a private `_styles.py` (`prepare` before the back end builds, `draw` after). With a `HeaderStyle`, header cells have no cell edges (lines are style artists) and `edges` defaults to "open"; an explicit `edges=` wins. `vertical_lines="groups"`: a line left of each top-level span through all levels; `"all"`: per level, left of each span. Row modes "titles" and "columns" as in design note section 6. `label_space` in em is turned into an axes fraction once at build, so it does not stay fixed on resize.

## [2026-12-18] decision | Inserted columns on table()
Coordinator, on the placement worker's question: `table()` gets a keyword-only `empty_cols=()` forwarded to `TableSpec.from_frame`. It gets no `label_cols`: extra label columns come from the row style (`rows=RowStyle(mode="columns")`), as decided earlier; the placement tests cover them on a Table built from a hand-made spec.

## [2026-12-18] decision | Gallery data and look
Owner: gallery examples use made-up, neutral, varied data; wide tables make poor thumbnails on the 400 x 280 px cards. Rules added to `devdocs/architecture.md` ("Data and look"); all four running workers told; existing examples go to the new item "Gallery polish", after the drawing workers are merged.

## [2026-12-18] decision | Self-contained examples
Owner: every gallery example runs when copied alone: no helper modules from `examples/`, only installed packages and top-level `mpltablelayers` names. Rule in `devdocs/architecture.md`; `tests/test_examples_self_contained.py` checks it (19 passed on main; a copy with `from mpltablelayers.grid import Selection` is caught). All current examples already follow it.

## [2026-12-18] done | Styler drawn
`mtl.table(styler)` draws what `read_styler` reads: background colours as the back end's cell fills, bold, italic, text colour, alignment, the Styler's display text, hidden rows and columns. Logic in private `_styled.py`; core change in `_table.py` only (imports, the `data` type, docstring, read before and apply after `Table(...)`). Behaviour change: `read_styler` warns once per unknown CSS property instead of one joined warning. Checked by the coordinator on main: `uv run pytest -q` 293 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; the example's figures viewed in the built gallery.

## [2026-12-18] done | Placement on the drawn table
`.loc` (labels, tuples, slices, masks, MultiIndex keys), `.iloc` and `.cells` select the right drawn cells, also with title rows, empty rows and inserted columns (`table(..., empty_cols=)`). Clearer errors for a label slice on unsorted rows and a mask of the wrong length; pandas' `PerformanceWarning` on unsorted lookups is silenced. Merged by hand with the Styler change in `table()`. Checked by the coordinator on main: `uv run pytest -q` 339 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; a Styler fill lands on the right drawn cell with an empty column inserted.

## [2026-12-18] done | Header and row styles drawn
`mtl.table(df, header=..., header_layout=..., rows=...)` draws header styles (presets plain, booktabs, boxed, grouped) and row styles (indent in em, titles, columns) as plain artists on `Selection.transform`. Merged by hand: one `table()` now takes `header`, `header_layout`, `rows`, `empty_cols` and a Styler. Change from the accepted proposal: in `label_columns` an outer label is a cell text in the first row of its run (as in pandas' sparsified index), not centred over the run. The row-labels example is now drawn with `indented_rows` instead of `make_table`. Checked by the coordinator on main: `uv run pytest -q` 372 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; gallery pages viewed.

## [2026-12-18] done | Layers on matplotlib tables
`layers.py`: `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`, `LayerGroup`, `map_cells`, and the configurations `shade`, `span`, `add_patch`, `rule`, `heat`, `annotate`, `add_note`, each a plain matplotlib artist on `Selection.transform`; `Selection` gets one-line delegates and `Table` gets `add_note`. `map_cells` draws one layer per drawn cell, so a selection that skips title rows leaves them clear. Old `SpanCell`/`CellEllipse` unchanged. Not yet checked on blume or wrapped plottable tables. Checked by the coordinator on main: `uv run pytest -q` 412 passed; strict Sphinx build exit 0, 0 warnings; lint passes on the changed files; two gallery pages viewed.

## [2026-12-18] decision | Notes on downstream users stay local
Owner: notes and rules about downstream packages that use mpltablelayers are not on GitHub. They live in the untracked folder `local/`. The committed hook `local-words` (`tools/check_local_words.py`) fails on any word from the untracked list `local/forbidden-words.txt`, and passes where the list is missing, as in CI. Checked: a planted word fails the check, clean files and a missing list pass, and the hook passes on all files.

## [2026-12-18] decision | Charts in cells API
Coordinator, on the charts worker's proposal (owner may rename before 0.1): flat plot functions `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range` in a new `cellaxes.py`, each turns the axis off; `mtl.add_axes(sel, pad=0, **kw)` and `Selection.add_axes(...)` return a plain axes built on `AxesLayer`; `Table.plot(col, fn, *, sharex=True, sharey=True, pad=0, keep_text=False, **kw)` gives one axes per body cell of a data column, shares the scale through matplotlib's `sharex`/`sharey`, skips missing values and blanks the covered texts unless `keep_text=True`.

## [2026-12-18] decision | Alignment API
Coordinator, on the alignment worker's proposal (owner may rename before 0.1): flat `align_below(t, ax, col_edges=None, pad=4)` and `align_beside(t, ax, row_centers=None, side="left", pad=4)`. Without edges or centres, data columns sit on 0..n-1 as `ax.bar` on categories, body rows as `ax.barh`; dates and category strings go through the axis' units at each layout. `pad` is in points from the axes edge, not from the tick labels. Row heights (and column widths beside) are fixed in inches as read at the call. Both return None; a second call on the same table replaces the first. No core change: the aligner is one more layout hook.

## [2026-12-18] done | Layers on blume and plottable, charts in cells, alignment, packaging basics
Merged four worker branches on main: `table(..., backend="blume")` and `Table.wrap` for plottable (every layer but `span`); `cellaxes.py` (`add_axes`, `plot_column`, `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range`); `align.py` (`align_below`, `align_beside`); `py.typed`, `CHANGELOG.md`, `tests/test_public_api.py`, README, `__version__`, the tagline as package description. The two layers gallery sections are one. Checks by the coordinator: `uv run pytest -q` 562 passed; strict Sphinx build exit 0, 29 of 29 examples, no warnings; prek on the changed files passes; sparklines, alignment and plottable pages viewed.

## [2026-12-18] done | Styler, placement, header and row label modules
Closed after review by the coordinator (tests and strict build at each merge, see the entries above); the owner looks at their gallery sections at the end of Gallery polish.

## [2026-12-18] decision | Scope and autonomy for 0.1
Owner: the coordinator merges and commits checked worker results without asking; it stops for undecided public API and for anything outward (push, release, PyPI). Hard cut: all old helpers go (`make_table`, `add_hierarchical_header`, `apply_table_*`, `add_table_*`, `add_plottable_*`, `SpanCell`, `CellEllipse`); no downstream user imports them. Into 0.1: the small fixes, `t.rows[key]`, `table(..., formats=)` and `t.artists` (names as proposed). Gallery polish with a free hand; the owner looks at the end. `publish.yml` moves to trusted publishing; the pre-commit ruff pin follows the lock.

## [2026-12-18] done | Hard cut of the old helpers
Removed `table.py`, `annotations.py`, `plottable_compat.py` and `utils.py` (only `table.py` used `utils.py`) with their 15 public names and seven test files. Span resolution, shading, spans, outlines and arrows have tests on the new API (`test_headers.py`, `test_layers.py`), so no test was ported. `HeaderSpan` stays public, now the span type of `HeaderLayout` (`headers.py`); the old one had the same fields. `mtl.table` is imported directly: no module `table` shadows it any more. `_hooks.on_layout` no longer wraps a raw matplotlib table, since only the back-end tables (which call `run_hooks`) reach it; it raises `TypeError` for any other table (`tests/test_hooks.py`). Gallery "Headers": the two layout examples draw with `mtl.table(..., header_layout=)`; `plot_hierarchical_header.py` removed (the header presets example shows a MultiIndex header); the styled and logo examples merged into `plot_3_coloured_groups.py` (a span per header group, a Styler, stripes, a total rule, a circle, a note).

## [2026-12-18] decision | HeaderSpan stays public
Coordinator, on the hard-cut worker's question: `HeaderSpan` stays in `__all__`, now from `headers.py`, since it is the type of `HeaderLayout.spans`; same fields as the old export. Checks of the merged hard cut by the coordinator: `uv run pytest -q` 491 passed; strict Sphinx build exit 0, 27 of 27 examples; no removed name left in `src`, `tests`, `examples`, `docs` or README; the coloured-groups page viewed.

## [2026-12-18] decision | formats, artists and keep_text
Coordinator, on the table-additions worker's proposals: `table(..., formats=)` wins over a Styler's own formats, for the columns it names only; the formatter is not called on a missing value, which stays empty. `t.artists` is a new list on each access, sorted by zorder and stable on the order added (matplotlib's drawing order); removed artists are left out. `plot_column` keeps `keep_text=False`, so a list column under a chart shows no text without extra code.

## [2026-12-18] done | Small fixes and table additions for 0.1
Merged two worker branches. Fixes: `fontsize=` turns auto size off; `span` draws below the header-style rules; a frame of empty rows only raises a clear error (`""` stays an empty-row filler by design); `pd.NA` is a filler; `t.loc[:, col]` on a row MultiIndex (pandas 3 `InvalidIndexError`); API entries for the `Table` selectors. Additions: `t.rows[key]`, `table(..., formats=)`, `t.artists`, example `layers/plot_6_rows_formats_artists.py`. Checks by the coordinator: `uv run pytest -q` 523 passed; strict Sphinx build exit 0, 28 of 28 examples; prek on the changed files passes; the new example viewed.

## [2026-12-18] done | Clean lint and trusted publishing
`uv run prek run --all-files` passes with no changes (ruff pin v0.9.0 → v0.15.6, as in the lock; one long line in `examples/run_all.py`; CONTRIBUTING links `j178/prek`). `publish.yml` builds with `fetch-depth: 0`, `uv build` and `twine check`, then publishes by trusted publishing with no environment, as the owner's PyPI publisher has none; it passes the GitHub workflow schema (`check-jsonschema`); the first real run is the `v0.1.0` release. pytest 523 passed.

## [2026-12-18] done | Gallery polish (worker part)
Merged: 27 examples in 9 sections in tour order (a first table, selections, headers, row labels, Styler, layers, charts in cells, alignment, other back ends); `docs/_scraper.py` saves figures with `bbox_inches="tight"` for clean cards; one look (font 11, shade `#e3eef8`, accents `#4a7ab5`, `#c0504d`); section intros and `docs/status.md` links current; rules in `devdocs/architecture.md`. Checks by the coordinator: `uv run pytest -q` 522 passed; strict Sphinx build exit 0, 27 of 27 examples; `uv run prek run --all-files` passes; gallery index viewed. Open: the owner's look.

## [2026-12-18] done | Gallery polish
The owner looked at the gallery: ready for 0.1.

## [2026-12-18] done | First release 0.1.0
`main` pushed by the owner; the coordinator published the GitHub release `v0.1.0` with `gh release create` (notes from the CHANGELOG). The "Publish Package" workflow passed by trusted publishing (42 s); `uv pip install mpltablelayers` in a fresh Python 3.12 environment gives version 0.1.0 with 53 public names; saemeon.github.io/mpltablelayers answers 200. Open: the CI `typecheck` job fails (69 `ty` diagnostics, failing before 0.1 too).

## [2026-12-18] done | ty check passes
`uv run ty check` exits 0 (was 69 errors). Annotations fixed at the source (`Backend.cell -> Cell`, a typed `artist` property, read-only protocol members in `_spec.py`); private `get_axes`/`get_figure` helpers in `_backend.py` raise a clear `ValueError` when an artist has no axes or figure; six `ty: ignore` comments where matplotlib's stubs are wrong (private methods, `Literal` alignments, `get_fontsize`) and one where ty cannot narrow a tuple by `len()`. No real bug found. Checks by the coordinator: ty "All checks passed!"; pytest 522 passed; prek passes; strict Sphinx build 27 of 27. CHANGELOG now has a `0.1.0` section and a new Unreleased one.

## [2026-12-18] decision | No covered values in examples
Owner: covering cells to hide values (a black box, a span) is bad practice, since in PDF and SVG the covered text stays in the file and can be copied. The library allows it, but no example does it; the `span` docstring has a Notes section that says to leave the value out of the data (`formats=`) instead. Checked: no example hides values today.

## [2026-12-18] decision | First-look fixes: no new names
Coordinator, on the first-look worker's proposals: label columns grow to fit their texts at each layout when the font size is fixed, with no new keyword (`label_width=` stays an Idea); after empty rows are dropped, a float column whose missing values were all in empty rows and whose values are whole becomes int64, in `t.data` too; a column MultiIndex without `header=` uses `boxed` with the back end's closed edges (texts centred, no corner box); flat columns unchanged.

## [2026-12-18] done | First-look fixes for 0.1.1
Merged: label columns grow to fit with a fixed font size; whole-number columns stay int64 after empty rows are dropped (also in `t.data`); a column MultiIndex without `header=` draws `boxed` spans with closed edges. 12 regression tests in `tests/test_first_look.py`, each seen failing by the worker; existing grid tests updated to "1" instead of "1.0" and span texts. Checks by the coordinator: pytest 537 passed; ty passes; `prek run --all-files` exit 0; strict Sphinx build 27 of 27; the row-labels page shows "412" without `Int64`.

## [2026-12-18] done | Type check passes in CI
CI "Checks" passed on 91a70da. The repo has no `PYPI_API_TOKEN` secret (no Actions secrets at all), so nothing was left to delete on GitHub.

## [2026-12-18] done | Release 0.1.1
Coordinator published `v0.1.1` with `gh release create` on 9971136 (notes from the dated CHANGELOG section). The publish workflow passed; PyPI lists 0.1.0 and 0.1.1, and `uv pip install mpltablelayers==0.1.1` in a fresh environment gives version 0.1.1.

## [2026-12-18] decision | Scope of 0.2
Owner: 0.2 features come before the house-package port (another session does the port): data bars and icons, footnote marks, brackets and badges, table-to-chart links. The coordinator decides new public names, following matplotlib and pandas vocabulary, and logs each; the owner reviews them in the gallery before 0.2.

## [2026-12-18] decision | Names for data bars and icons
Coordinator, on the worker's proposal: `data_bars(sel, *, vmin, vmax, color, negative_color, height, pad, zero_line)` (Excel's term; shared scale from min(0, min) to max(0, max), NaN skipped, bars below the text); `add_icons(sel, thresholds, icons, *, colors, loc, offset)` with classes as `np.digitize`; `delta_arrows(sel, *, up, down, colors, loc)` by sign, nothing at 0 or NaN. Three functions, not one, because arrows by sign need no thresholds and no mark at 0. Each returns a `LayerGroup`; `Selection` delegates; module `cellmarks.py`.

## [2026-12-18] decision | Footnote names and note stacking
Coordinator, on the footnote worker's proposal: `add_footnote(selection, text, *, marks=None, **props)` with `marks` "numbers", "letters", "symbols" or a sequence; numbering in reading order of the first marked cell (as gt); the same text reuses its mark; the note list is one Text per table, `layer.notes`; module `footnotes.py`. Notes below a table (each `add_note(side="below")` and the footnote list) stack in the order added; before, two notes overlapped.

## [2026-12-18] decision | Names for table-to-chart links
Coordinator, on the worker's proposal: `add_row_axes(sel, pad=0, **kw)` (x = i at the centre of the i-th column, exact for unequal widths) and `add_column_axes(sel, pad=0, **kw)` (y = i the i-th row from the top); `add_color_key(sel, colors, *, kind, side, size, pad)` with colours or artists; `add_connection(sel, to, axes, xy=(1, 0.5), **kw)`, renamed from the proposed `connect`, which is too generic in a flat namespace. `Selection` delegates; module `links.py`; `cellaxes.add_axes` unchanged.

## [2026-12-18] decision | Names for brackets and badges
Coordinator, on the worker's proposal: `add_bracket(selection, side="right", text=None, *, kind="square"|"curly", outside=False, pad, depth, labelpad, textprops, **props)` returning a `LayerGroup`; `add_badge(selection, text, *, side="right", offset=2, **props)` returning a `TextLayer` (a negative offset puts it inside the cell). `side` takes left, right, above, below, as `rule` and `add_note`. `Selection` delegates; module `brackets.py`; one Line2D on a transform from `Selection.transform`, with depth in points.

## [2026-12-18] decision | Every function on a selection or table is also a method
Owner: a public function whose first parameter is a selection or a table has a method of the same name (one-line delegate). Rule in `devdocs/architecture.md`; `tests/test_public_api.py::test_function_has_a_method` checks it (failed on `align_below`, `align_beside`, `plot_column` before the fix). Added `Table.align_below`, `Table.align_beside`, `Table.plot_column`; `Table.plot` stays as the short form. Exceptions: `selection_transform`, `map_cells`.

## [2026-12-18] done | Data bars and icons
Merged `cellmarks.py` (`data_bars`, `add_icons`, `delta_arrows`, with `Selection` methods), 27 tests in `tests/test_cellmarks.py` on matplotlib and blume, example `layers/plot_5_data_bars_icons.py`; a scratch `tests/_tmp_t.py` of the worker went to `tmp/`. Checks by the coordinator: pytest 582 passed; ty passes; prek passes; strict Sphinx build 28 of 28; the example page viewed.

## [2026-12-18] done | llms.txt for agents
The docs build writes `llms.txt`, `llms-full.txt` and a Markdown copy of each page with sphinx-llm 1.2.0 (`sphinx_llm.txt`; `sphinx-llms-txt` is deprecated in its favour). llms.txt is the llmstxt.org proposal (v2.1), served from the site root by GitHub Pages. Timing pages, genindex and search are excluded; `llms_txt_details` gives the core API in a paragraph. A logging filter in `conf.py` drops only the Markdown builder's "unknown node type" warnings, so the strict build stays strict otherwise. Checks: strict build exit 0, 28 of 28 examples; llms.txt lists 42 pages; llms-full.txt 145 kB.

## [2026-12-18] done | Brackets and badges
Merged `brackets.py` (`add_bracket`, `add_badge`, with `Selection` methods), 26 tests incl. rendered pixels after a resize, example `layers/plot_brackets_badges.py`; two transform gotchas in `devdocs/memory.md`. Checks by the coordinator: pytest 613 passed; ty passes; prek passes; strict Sphinx build 29 of 29; the example page viewed.

## [2026-12-18] done | Footnote marks
Merged `footnotes.py` (`add_footnote` and `Selection.add_footnote`), 51 tests incl. rendered pixels after a resize, example `layers/plot_5_footnotes.py`; notes below a table now stack in the order added (fix in `layers.add_note`). At merge, a loop variable `layers` that shadowed the module was renamed (ruff F402). Checks by the coordinator: pytest 667 passed; ty passes; prek passes; strict Sphinx build 30 of 30; the example page viewed.

## [2026-12-18] done | Table-to-chart links
Merged `links.py` (`add_row_axes`, `add_column_axes`, `add_color_key`, `add_connection`, each with a `Selection` method), tests incl. rendered pixels after a resize and after a column width change, two examples in the new gallery section `chart_links`. The worker found and fixed the stale-transform bug of `devdocs/memory.md` in the row axes (`pass_through = True` on the scale transform). Checks by the coordinator: pytest 696 passed; ty passes; prek passes; strict Sphinx build 32 of 32; both example pages viewed. All four 0.2 features are now on main; next is the owner review of the new names in the gallery.

## [2026-12-18] decision | Name families; add_patch is outline, add_icons is icons
Owner agreed after a review of all 66 public names: names form families by their first word (`add_*` adds a separate object; a plain verb draws on the box of the cells; a plural noun draws one mark per cell by its value; `align_*`, `cell_*`, `expand_*`, `breaks_*`). Two names broke it: `add_patch` (draws a shape around the cells, unlike matplotlib's `Axes.add_patch`, which adds a given patch) is now `outline`, a hard cut (alpha); `add_icons` (new in 0.2) is now `icons`, and its parameter `icons` is now `glyphs`. Presets (`plain_header` and the row presets) are left as they are. Rule in `devdocs/architecture.md`. Checks: pytest 696 passed; ty passes; prek passes; strict Sphinx build 32 of 32.

## [2026-12-18] done | README with an example and "Under the hood"
The README now has badges, a figure at the top (two header levels, indented rows, shaded rows, data bars, an outline, a footnote, a bracket, a note), its code under "Example", "What it provides" by name family, and "Under the hood" (selection transform, plain artists). Modelled on the busdayaxis README. `tools/readme_figure.py` draws `docs/assets/showcase.png` from the README code; `tests/test_readme.py` runs every README code block (seen failing with `add_patch`). Checks: pytest 697 passed; ty passes; prek passes.

## [2026-12-18] decision | Triage of the wrapper feedback (14 points)
A house-style wrapper on 0.1.1 sent 14 friction points. Grouped into six backlog items under the new topic "Layout control" in ROADMAP.md: sizes in points at draw (points 1, 2, 9, 14), header style options (3, 4, 5), header breaks by default (7, with a Q!), title row options (6, 11), alignment below the tick labels (8), small fixes (10, 12, 13, with a Q). The ideas `label_width=` and "column widths in em" merged into "Sizes in points at draw". Checked: `RowStyle(mode="titles")` differs from "indent" only for a first-level label with its own row; noted as a docstring task.

## [2026-12-18] decision | README example: short code
Owner: the README figure must come from simple code that shows how little a rich table needs. The example is now 5 data lines, one `mtl.table` call and five one-line layers (data bars, outline, footnote, bracket, note); the row MultiIndex is `from_product`, so the title rows come from the index, and the row shading is gone. Checks: README test passes; prek passes; figure redrawn with `tools/readme_figure.py`.

## [2026-12-18] decision | Layout control: three answers; scope stays
Owner answers on the wrapper feedback: header breaks on by default when `mtl.table` expands columns, with a `breaks=` keyword; cell properties get one general `Selection.set` (styles apply theirs through it, Styler styles too) instead of a keyword per need; `add_axes` gets `frameless=True`. The owner first put "Layout control" into the 0.2 scope, then withdrew it as a mistake: it stays its own topic, in the backlog.

## [2026-12-18] decision | Cell axes frameless by default
Owner: an axes from `add_axes`, `add_row_axes` or `add_column_axes` has no frame, ticks or face by default, like the `cell_*` charts; `frameless=False` opts out for a normal axes. No custom Axes subclass (other code and styling libraries expect a plain axes). Replaces the opt-in `frameless=True` decided earlier today. A change to 0.1 behaviour, allowed in alpha.

## [2026-12-18] decision | Cell axes option: axis_off=True
Owner: the option is `axis_off=True` by default, `axis_off=False` for a normal axes. "frameless" was the wrong word: in matplotlib the frame (`frameon`) is the axes patch, while the option turns the axis off (`set_axis_off`). Considered: `axis=True` to opt in; the owner preferred `axis_off`.

## [2026-12-18] decision | Layout control is part of 0.2
Owner: steps 5 to 11 (all layout control items) belong to 0.2; the release waits for them. `Selection.set` is split out as its own item (it is the base of the header and title row options) and absorbs the idea of hiding header or label texts. Order: header breaks, small fixes, alignment and the `Selection.set` design start now; sizes in points after `Selection.set` merges (both touch the core); header style and title row options build on `Selection.set`.

## [2026-12-18] decision | Selection.set design approved
Owner approved `devdocs/design-selection-set.md` (in the worker's worktree) with all proposals: `sel.set(**props) -> Selection`, method only, matplotlib keys and aliases, each key with one fixed target (patch keys to the cell, text keys to the text; `visible=False` hides texts), a span-text registry replaces gid lookups, styles and the Styler apply through it, last call wins; flat keys; `height` as a multiple of the default row height; record only what a layout re-applies (row heights, span text position and size); warn once on `fontsize` with auto font size; vertical pad fixed at 0.25 em. On plottable, height, va, pad and visible_edges raise NotImplementedError.

## [2026-12-18] done | Header breaks by default
With a header style, `mtl.table` applies `breaks_frequency` and `breaks_empty_labels` when it expands columns, for a DataFrame and a Styler; `breaks=` changes them, `breaks=[]` turns them off. Accepted worker choices: the default applies only with a header style (a plain MultiIndex keeps its spans); `breaks` with `header_layout` raises ValueError; the default list stays private. Check by hand: Period columns 2025Q3, 2025Q4, 2025, 2026Q1, 2026Q2 give "2025" over 0-1, "2025" over 2, "2026" over 3-4.

## [2026-12-18] done | Small fixes from the wrapper feedback
Optional extra `mpltablelayers[styler]` (jinja2), named in the README, docs and the `table` docstring; no ImportError, since pandas fails at `df.style` before mpltablelayers runs. The error for an empty outer row label says to write `("Row 1", None)`. `add_axes`, `add_row_axes`, `add_column_axes` take `axis_off=True` by default; `axis_off=False` for a normal axes.

## [2026-12-18] done | Alignment below the tick labels
`align_below` and `align_beside` measure the axis' tight box (tick labels, axis label, offset text) at each draw; `pad` counts from there, or from the spine when the axis has no labels on that side. The x axis label is included, so the table sits below it. Four tests failed on the old code (table top 186.1 px against 55.0 px expected).

Checks by the coordinator after merging all three: pytest 715 passed; ty passes; prek passes; strict Sphinx build 32 of 32; the period-columns and trend-across-rows pages viewed.

## [2026-12-18] done | Selection.set
`sel.set(**props) -> Selection` as approved (`devdocs/design-selection-set.md`): `_cellprops.py` routes keys to cell or text, records row heights (`Table._row_heights`) and span texts (`Table._span_texts`, replacing gid lookups); va top/bottom in matplotlib and blume cells with a 0.25 em pad; header style, row style and the Styler apply through `set`. Example `selections/plot_3_set_properties.py`. Fixed on the way: Styler CSS on a spanning header label reaches the label. Checks by the coordinator: pytest 743 passed (27 new tests failed before, incl. rendered pixels after a resize); ty passes; prek passes; strict Sphinx build 33 of 33; all 131 existing gallery images identical before and after (pixel compare); new example viewed. Feedback taken into the roadmap: `t.titles` selector (title row options), the height base after `align_below` (sizes in points).

## [2026-12-18] done | Header style options
Header row height, vertical alignment and edge width go through `Selection.set` (`t.header[:].set(height=1.4, va="bottom")`, `t.cells[:, :].set(linewidth=...)`); no new `HeaderStyle` fields (owner: one general `set`). New value `vertical_lines="labels"` (name decided by the coordinator): one line left of each header label, none left of a blank repeat, with both span kinds. Fixed: "all" and "groups" drew two overlapping lines in one column. Example `headers/plot_4_header_options.py`.

## [2026-12-18] done | Title row options
`Table.titles` (a property; title rows have no data keys) selects the title rows with their title texts, so `t.titles.set(height=, ha=, va=, pad=)` styles them; `RowStyle.title_props` takes the same keys. The `mode` docstring says when "titles" differs from "indent". The fixed 2 pt offset was already gone with `Selection.set`. Example `rows/plot_3_title_rows.py`; `selections/plot_3_set_properties.py` uses `t.titles`.

Checks by the coordinator after merging both: pytest 766 passed; ty passes; prek passes; strict Sphinx build 35 of 35; 134 existing gallery images identical before and after (pixel compare); both new examples viewed.

## [2026-12-18] decision | Sizes in points at draw: design approved
Owner approved `devdocs/design-sizes-at-draw.md` (worker worktree): one size record per table, turned into cell sizes at each draw; em = the base font size (`fontsize=`, else 10 pt); rows 1.2 em. Choices: F1 keep both modes (with `bbox=` rows fill the box, without it rows keep points); G1 the larger of a set height and the text height wins; labels always fit their texts, also shrinking and under the auto font size (A1), plus a `label_width=` keyword in em on `mtl.table` (L2), sharing one implementation with `set(width=)`; P1 `pad` in em (hard cut); no `row_height=` keyword. Expected output changes: rows 12 to 13.2 pt with `fontsize`, label and data widths, multi-line rows, title pads.

## [2026-12-18] decision | Other table outputs: scope
Owner: after 0.2, design exports of a table to other tools (house-package exporter first; HTML, Excel and dashboard tables as candidates). An export covers structure and cell styling; layers may be rudimentary or left out, since going beyond other tools is the reason for a matplotlib base. The internal description of the table stores whatever an export can use. Backlog item "Table outputs design".

## [2026-12-18] decision | Uses of the core: four items, names
Owner: expand the gallery and build what the ideas need, during 0.2. All six ideas became items: a chart row under the table (empty last row kept), an ideas cleanup, a highlight family, more gallery examples. Names decided by the coordinator: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null` with `axis=` (pandas `Styler`); `map_cells(..., na_action=)` with `"ignore"` as default (pandas `DataFrame.map`); `cell_winloss`, `cell_bullet` (the `cell_*` family).

## [2026-12-18] done | Chart row under the table
An empty row at the end of the data (`("_", None)`, `""`, `"_chart"`) is kept and drawn below the last row, so it can hold a chart; example `chart_links/plot_2_chart_row.py` draws monthly totals as bars with `add_row_axes` in a row made 3 times taller with `set(height=3)`. Changed: a header style's bottom rule now runs below such a row (CHANGELOG says so).

## [2026-12-18] done | Ideas cleanup
`tests/test_examples_cells.py` runs each example cell by cell as sphinx-gallery does and fails when a later cell changes a saved figure or a cell saves an empty one (depends on sphinx-gallery's private `split_code_and_text_blocks`, 2 return values in 0.22; skips without sphinx-gallery). Brackets and badges tested on plottable (4 tests, no code change needed). `devdocs/design-table-object.md` marked as history where it plans the old helpers. `map_cells(..., na_action="ignore")`, `None` draws on cells without a value. `layers/plot_4_selection_gaps.py` already shows one shade per cell.

## [2026-12-18] done | Highlight family
`highlight.py`: `highlight_max`, `highlight_min`, `highlight_between`, `highlight_null` (pandas `Styler` names, `axis=` as pandas; `highlight_null` has no axis, as in pandas); one `PatchLayer` per cell; numbers only (text cells take no part); example `layers/plot_6_highlights.py`; the family is in the name families. Open: the default colour, light yellow `#fbe7a1`, for the owner.

Checks by the coordinator after merging all three: pytest 858 passed; ty passes; prek passes; strict Sphinx build 37 of 37; 141 existing gallery images identical before and after; the chart-row and highlight pages viewed.

## [2026-12-18] decision | Highlight default colour
Owner: highlights default to the light shade `#e3eef8` of the gallery look, not the yellow `#fbe7a1` the worker proposed.

## [2026-12-18] done | Sizes in points at draw, merged (one point open)
Merged from the sizes worker: `_sizes.py` lays out rows and columns in points at each draw; labels fit their texts, `label_width=`, `set(width=)` in em, `pad` in em, `Table._sizes` (font size, indent, each row and column in points, table box in figure fractions) for exports. Coordinator checks: pytest 880 passed (after giving the chart-row fixture `equal_columns`); ty and prek pass; strict build 38 of 38; 35 gallery images identical, 54 changed, mostly narrower label columns and wider data columns; chart row, first table, highlights and brackets pairs viewed. Open: label cells keep matplotlib's pad of 10 % of the width, so one-letter labels touch the edges.

## [2026-12-18] done | More gallery examples
Eight new examples: zebra stripes (rows/), correlation circles, confusion matrix, weekly timetable (layers/), schedule and rank change (chart_links/), small multiples (tables/), win/loss and bullet (charts_in_cells/); new cell charts `cell_winloss` and `cell_bullet` with 5 tests. Coordinator checks: pytest 903 passed; ty and prek pass; strict build 46 of 46, 0 warnings; 91 existing images identical; all 9 new images viewed. For the owner: spacing in the rank change, win/loss proportions, light heat colours, timetable colours.

## [2026-12-18] decision | Selections by condition: an idea for after 0.2
Owner asked about queries in selections and a Polars-like expression API. Recorded as an idea with two options (pandas mask/callable in `loc` plus `where`, or expressions); decide after 0.2.

## [2026-12-18] done | Sizes in points at draw: label margin
Label cells pad their text by `LABEL_PAD_EM = 0.5` (header corner cells too), in placement and in the fitted width; `set(pad=)` overrides it; blume keeps its own pad. Fixed: with a pad in em, `get_required_width` returned pixels where matplotlib's auto font size expects table coordinates, so auto font size fell to 1 pt (also for any `set(pad=)`). 6 new tests, 9 old expected values recomputed by hand. Coordinator checks: pytest 909 passed; ty and prek pass; strict build 46 of 46; 68 of 100 images changed, 6 pairs viewed (labels 0.5 em from the edge, layouts unchanged). This closes the item.

## [2026-12-18] decision | Selections by condition mirror pandas
Owner: support conditions in selections by mirroring pandas (masks, functions, `pd.col` expressions, `where`), not a Polars expression API; the redundancy is no worse than pandas' own. Phase 1 (loc with functions and expressions, errors instead of silent empty selections) can go into 0.2. Header cells are reached by functions on column labels, as pandas allows in the column position.

## [2026-12-18] decision | Shapes on selections with gaps; Styler a minor route
Owner: layers on a selection with gaps should offer shape options. Names decided by the coordinator: `per="cell" | "block" | "box"`, default "block" (a rectangular selection keeps its one shape), plus "region" for `outline` (one blocky outline along the cells). The docs lead with selections; the Styler becomes a minor import route, kept apart in `styler.py` (reading) and `_styled.py` (applying through `Selection.set`).

## [2026-12-18] decision | Selection engine and verbs; selection coverage
Owner: the package is a selection engine plus verbs; expression and function keys are the way forward. Written into `devdocs/architecture.md` as load-bearing. New item "Selection coverage": `pd.col` on row-index levels (as `query`) and on header levels (`columns.to_frame()`), set operations `|`, `&`, `-` (as `pandas.Index`), title keys, header levels by name, label cells of one level. Checked by the coordinator: `index.to_frame()` and `columns.to_frame()` evaluate `pd.col` on level names, unnamed levels as `0`, `1`.

## [2026-12-18] done | Selections by condition
`t.loc`, `t.rows`, `t.labels`, `t.iloc` and `t.header` take pandas keys: masks, functions of `t.data` (before: a function saw a frame of positions and could select WRONG cells), `pd.col` in the row position (pandas 3; a `pd.col` in the column position raises `TypeError`, on a MultiIndex top level `ValueError`). `Selection.where(cond)` as pandas' `where`. `shade`, `outline`, `rule` take `per="block" | "cell" | "box"`, `outline` also `"region"`; blocks in reading order, a rectangle is one block; `heat` has no `per` (one colour per cell anyway). Highlight family is `where` plus a shade. Docs lead with selections; `docs/styler.md` is the Styler's one page; `headers/plot_3_coloured_groups` no longer uses a Styler. README quick start and the new example use `pd.col`, so they skip on Python 3.10 (pandas 2.3). Coordinator checks: pytest 1016 passed; ty and prek pass; strict build 47 of 47; 99 of 100 images identical, `layers/plot_4_selection_gaps` changed on purpose; the 4 new figures viewed.

## [2026-12-18] decision | Per cell or per group
Owner: verbs differ in acting per cell or per group. `per=` stays the one switch and goes on every verb where both make sense (`annotate`, `add_badge`); each verb states its natural mode; `Selection.iter_cells()` is the plain loop; no `sel.each` proxy.

## [2026-12-18] done | Selection coverage
`pd.col` names a data column or a row-index level on the row side (as `query`; a name that is both raises), and a column level name on the header side (`columns.to_frame()`); set operations `|`, `&`, `-` on selections of one table; `t.titles[key]`; header levels by name; `t.labels[rows, level]`; `Selection.iter_cells()` in reading order. Example `selections/plot_5_levels_and_set_operations.py`.

## [2026-12-18] done | Per cell or per group
`annotate` and `add_badge` take `per=` (default "block", through shade's `_split`); on a selection with gaps `annotate` now gives one text per block (`per="box"` keeps the old result). `span` and `add_bracket` raise `TypeError` on `per=`. Every verb's docstring states its natural mode (the coordinator added the sentence to `Selection.set`); the three modes are listed in `devdocs/architecture.md`. Coordinator checks after merging both: pytest 1083 passed; ty and prek pass; strict build 48 of 48; 104 existing images identical; 3 new figures viewed.

## [2026-12-18] done | Generic selection engine
`src/mpltablelayers/_select/`: `spec.py`, `headers.py`, `rows.py`, `periods.py` (moved), `cells.py` (`Cells`: positions, blocks, `iter_cells`, `|`, `&`, `-`, `where`), `pdcol.py`, `keys.py` (selectors `loc`, `iloc`, `rows`, `labels`, `header`, `cells`, `titles`, `body`; `Indexer(spec, select, data=None, wrap=None)`). Imports pandas and numpy only and nothing from the parent package; `grid.Selection` subclasses `Cells` and adds the table, transform and verbs. `tests/test_select_engine.py` stubs the parent package in a fresh interpreter and asserts no matplotlib module is loaded; the coordinator saw it fail on a planted `import matplotlib.pyplot`. Coordinator checks: pytest 1084 passed; ty and prek pass; strict build 48 of 48; 107 gallery images identical. Public API unchanged.

## [2026-12-18] done | Outlines above cell borders
`OUTLINE_ZORDER = 2.7` (`_backend.py`): a `PatchLayer` without `zorder` and with a transparent face (`outline`, `highlight_*` with `fill=False`) and `rule` draw above cell edges and texts (2.5), spans (2.55) and header rules (2.6), below layer texts (3). Outlines cannot sit between cell edges and cell texts: the table draws both in one artist. Bands listed in `devdocs/memory.md`. `pad` workarounds removed except two that do more (dashed grey `highlight_null`; the `per=` comparison). 10 pixel tests (5 layers on matplotlib and blume) failed on the old code.

## [2026-12-18] done | Connections between tables
`add_connection(selection, to, axes=None, xy=(1, 0.5), *, to_xy=(0, 0.5), **kwargs)`: `to` is a data point with `axes`, or a selection of any table in the figure; a selection with `axes` or a point without raises `TypeError`; `to_xy` is ignored with a data point. The rank-change example connects the two tables directly. Coordinator checks after merging both: pytest 1099 passed; ty and prek pass; strict build 48 of 48; 107 images compared, 8 changed as the outlines worker listed (outlines on borders); 3 pairs viewed.

## [2026-12-18] done | Empty rows by key
`RowLayout.empty_index` keeps the keys of dropped empty rows; a label, tuple (full or partial) or list in `t.rows`, `t.loc` and `t.labels` selects every drawn row with that key, data and empty rows together, as pandas does for a repeated key; slices, masks, functions and `pd.col` stay data rows only. `values` gives None on empty-row cells; `where` drops them. The chart-row example uses `"_chart"` instead of `t.cells[-1, ...]`. Owner: `where` on a selection without body cells keeps raising (as for title rows), not an empty selection. Coordinator checks: pytest 1114 passed; ty, prek and the engine import guard pass; strict build 48 of 48; 107 images identical.

## [2026-12-18] decision | Python 3.11 and pandas 3 floors; 0.2.0 dated
Owner: Python 3.11 minimum. The coordinator also set `pandas>=3.0`, so `pd.col` (README quick start, two examples) works for every user; pandas 3 itself needs Python 3.11. Classifiers, CI matrix and ruff `target-version` follow; ruff's UP042 made `Region` an `enum.StrEnum`. CHANGELOG dated as 0.2.0 (2026-12-18), owner releases as `v0.2.0`. Checks: pytest 1114 passed on Python 3.14 and on 3.11; ty and prek pass; strict build 48 of 48; 107 images identical.

## [2026-12-18] done | Release 0.2.0
Owner pushed `cd05a31` and created the GitHub release `v0.2.0`; CI (Test, Docs, Checks) and Publish Package passed; PyPI serves 0.2.0 (`requires_python >=3.11`, `pandas>=3.0`).

## [2026-12-18] decision | Public selection engine
Owner (in chat, after a request via the chart IR session): make `Cells` and `TableSpec` public, add `Cells.rects()` (the block contract agreed with chartbridge) and the `GridLike` protocol. Consumer: the house package's table builder. No push or release without the owner.

## [2026-12-18] done | Engine public API
`Cells` and `GridLike` are public (`TableSpec` already was). `Cells.rects()` gives the block contract agreed with chartbridge: `(row_start, row_stop, col_start, col_stop)`, 0-based, half-open, on the drawn grid; exact and disjoint, in reading order of their top-left cells; each grows right, then down (not always the fewest). `GridLike` (runtime-checkable protocol): `index`, `columns`, `drawn_rows`, `drawn_cols` (tracks with `region: str`, `pos: int`), `title_labels`; `TableSpec.title_labels` added. The selectors read the grid through private free functions in `_select.gridlike`; regions compare with `==`, so plain strings work. `header_row` now finds the header track by level instead of assuming header rows on top. Open point: empty-row keys exist only on a `TableSpec` (`RowLayout.empty_index`); another grid reaches only data rows by key; an optional `empty_keys` member when a consumer needs it. Worker: tests seen failing first (`test_rects` 12 failures, `test_gridlike` import error); random test is a seeded rng loop, 300 selections on 4 specs. Coordinator checks: pytest 1148 passed; ty and prek pass; strict build 48 of 48; 107 images identical.

## [2026-12-18] finding | Verb pattern and audit
Every public verb takes a `Selection` first and returns a layer, except `add_axes`, `add_row_axes`, `add_column_axes` (return `Axes`). Verbs in `brackets`, `links`, `footnotes` use private helpers of `layers` and `_backend`; `span` and `rule` use private z-order constants; the 27 `Selection` methods are hand-written `(*args, **kwargs)` delegates. Draft pattern in `devdocs/architecture.md`; plan in ROADMAP topic "Pluggable verbs". Test coverage 97% of lines (3911, 113 missed).

## [2026-12-18] decision | Pluggable verbs scope
Owner: yes to the public drawing-order bands, the public verb toolkit with an import test, and the own-verb gallery example; verbs as methods by one mechanism is "maybe" and moves to Ideas. The own-verb example therefore keeps the verb a function.

## [2026-12-18] decision | Verb pattern liked; return rule open
Owner likes the verb pattern draft and wants the gallery example on extending. Owner raised chaining: verbs could return the selection. Open question on the roadmap (options: selection, layer, layer with forwarded verbs). 124 of about 130 verb calls in the gallery discard the result.

## [2026-12-18] decision | Base layers complete and composable
Owner: the base-layer level must be complete, with atomic elements and collections that combine again, so the package stands on a powerful core. Design proposal first (from the verb toolkit worker), then the owner's go.

## [2026-12-18] decision | Verbs return the selection
Owner: yes to chaining; verbs return the selection, layers stay reachable through a table registry. Open: whether `add_*` verbs return what they add (proposed yes).

## [2026-12-18] decision | add_* verbs return what they add
Owner: yes. Family rule: a plain verb returns the selection; an `add_*` verb returns what it adds.

## [2026-12-18] done | Verb toolkit public
New public names (coordinator kept the worker's choices): `Cells.split(per="block")` (parts a verb draws one shape on; inherited by `Selection`), `refuse_per(verb, props)`, `Selection.get_table()`, `get_axes()`, `get_figure()` (matplotlib's getter names; raise ValueError if unbound), bands `FILL_ZORDER`, `TABLE_ZORDER`, `SPAN_ZORDER`, `HEADER_RULE_ZORDER`, `OUTLINE_ZORDER`, `TEXT_ZORDER`. `Layer(selection, artists)` adds an artist that is in no figure yet to the table's axes, so `_place` stays private. `brackets`, `links`, `footnotes`, `span`, `rule` use only public names; `tests/test_verb_imports.py` fails on a private name from another module (exceptions: `Table._add_artists`, `_remove_artists`, `Cells._grid`). Gap: refit at layout needs `table.backend.on_layout` (in the base-layer design). Worker: new tests 15 failed on HEAD. Coordinator checks: pytest 1174 passed; ty and prek pass; strict build 48 of 48; 107 images identical. Base-layer proposal: `devdocs/design-base-layers.md`.

## [2026-12-18] decision | Base layers A+B, set callables, second review
Owner: build base layers A+B as one step, then C; `Selection.set` takes a function of the value (Todo). Second Gemini review: six points became ideas (column widths, splitting long tables, two-line cells, images, span texts in vector files, Styler coverage). Not taken: Polars/Narwhals input (owner: pandas only), hover tooltips (interactive back ends, out of scope).

## [2026-12-18] done | Base layers A+B
New public: `Layer(selection, artists, *, label=None)`, `Layer.label`, `get_label()`, `set_label()`, `Layer.parent`, `Layer.update_positions()` (the table calls it after each layout; replaces the four `on_layout` closures, so a removed layer is no longer refit); `LayerGroup(selection, layers, *, label=None)` as a sequence (`len`, iteration, `g[int]`, `g[slice]` and `g[label]` as views), live `artists`, `labels`, `add(layer)`; `Table.layers` (every layer in order; replaces `_add_artists`/`_remove_artists`). Every verb labels its layer with its name; parts by role (`span` "box"/"text", `add_bracket` "line"/"text", `data_bars` "bars"/"zero_lines", footnotes "footnotes"); `_DataBars` removed. `align` reruns the full table layout. Verb-import exceptions down to `Cells._grid`. Return types unchanged (option C next). Worker: 20 tests failed before the change; mutation check on the outline refit. Coordinator checks: pytest 1192 passed; ty and prek pass; strict build 48 of 48; 107 images identical; by hand: removing a shade group drops its 3 artists from `Table.artists` and leaves one layer in `Table.layers`. The worker's git branch commands were blocked by auto mode; the diff was taken against main.

## [2026-12-18] finding | Alignment on dates, images in cells, import times
`align_below` with `col_edges` as dates works on a date axis; the default edges assume categories. `add_axes` plus `imshow` puts an image in each cell. Import times: pandas 0.63 s, matplotlib.pyplot 0.56 s, mpltablelayers 1.05 s, narwhals 0.05 s. New owner questions on the roadmap: set through layers, Narwhals input; Todo: an "under the hood" docs page.

## [2026-12-18] decision | Generic alignment, image layer, pandas stays
Owner: generic alignment is the way (Todo); try an image layer (works: AxesImage on the selection transform, above FILL_ZORDER, added with add_image; 60 cells 0.08 s vs 0.20 s with add_axes); stay with pandas, no Narwhals engine (Narwhals has `nw.col` but no row index). Content layers (option b) still a question.

## [2026-12-18] decision | Content-layer proposal, alignment and image layer started
Owner: start a design proposal for content layers (option b), build generic alignment and the image layer; style sheets are an idea for later.

## [2026-12-18] finding | Content-layer proposal
`devdocs/design-content-layers.md`: recommends B1 (a size contract for layers in cells) now, B2 (offsetbox packers) next, C (everything as layers) later. Layout runs twice per draw (45% of a 0.36 s draw); an idea. Five owner questions on the roadmap.

## [2026-12-18] done | Image layer
New public: `ImageLayer(selection, image, *, pad=0, aspect="equal", **props)` (array, PIL image or file path; "equal" keeps the aspect, centred; label "image"; z-order `FILL_ZORDER + 0.5`, above fills, below cell edges and texts) and `images(selection, mapping, *, pad=0, aspect="equal", **props) -> LayerGroup` with `Selection.images` (dict, Series or function of the value, as `Series.map`; missing or None draws nothing; label "images"). Traps hidden: an `AxesImage(ax)` is added with `ax.add_image`; z-order above the fills; the extent goes through the constructor, since `set_extent` autoscales the axes. Gallery `layers/plot_7_images` (badges; a logo and a gradient band). Worker: 15 tests failed first. Coordinator checks: pytest 1212 passed; ty and prek pass; strict build 49 of 49; 107 images identical, 2 new viewed.

## [2026-12-18] decision | Return rule details, content layers, callables
Owner: `annotate` stays a plain verb returning the selection; `Selection.layers` (layers on these cells); `heat(..., colorbar=True)` plus `sel.layers["heat"][-1].mappable`; callables in `set` get the value, the whole cell on request. Content layers: B1 now, B2 next, C later; a content layer hides the cell text; `set(text=)` on it raises; public `CONTENT_ZORDER` (2.51) under `span`; `CellContent` on `offsetbox` packers. Engine import without matplotlib: later. chartir M14: deferred to the outputs design. 0.3.0: after step C, date to be decided. Owner idea: header, label and title cells have their labels as values (open question). Four coordinator ideas for the core: callables on the whole cell, shared scales, sub-box placement, tables sharing a layout.

## [2026-12-18] done | Generic alignment
New public: `align_columns(t, to, edges=None, *, side=None, pad=4)` (each data column between two neighbouring edges) and `align_rows(t, to, centers=None, *, side=None, pad=4)` (each data row centred on its value), also `Table` methods. `to`: an Axes (data converted by the axis: numbers, dates, categories), a Table (its drawn columns or rows) or a Transform (numbers in it; no `side`), as `xycoords` of `Axes.annotate`. Default edges come from the axis (categories, or a bar container of n bars); otherwise ValueError (hard cut: the silent -0.5..n-0.5 default on a numeric axis is gone). A swapped call raises TypeError. `align_below`/`align_beside` are shorthands, signatures unchanged. Owner chose the names over one `align(axis=...)`. Gallery `alignment/plot_2_tables_under_monthly_bars`. Coordinator checks: pytest 1236 passed; ty and prek pass; strict build 50 of 50; 109 images identical, 1 new viewed.

## [2026-12-18] done | Base layers step C: verbs return the selection
Plain verbs (`shade`, `outline`, `rule`, `span`, `heat`, `annotate`, `data_bars`, `icons`, `delta_arrows`, `images`, `highlight_*`, `map_cells`) return their selection, as functions and methods, so they chain; `add_*` verbs already returned what they add. New `Selection.layers`: the top-level layers of `Table.layers` that share at least one cell with the selection (overlap, so a whole-table `heat` shows up on one cell; a read-only view). New `heat(..., colorbar=False | True | dict)` (raises if `by` is not "all"). Migration idiom `layer = sel.shade().layers[-1]`; 17 examples and 9 test files migrated. Breaking, in CHANGELOG. The verb pattern in `devdocs/architecture.md` is now marked load-bearing (owner approved it; return rule built). Worker: 11 of 14 new tests failed first. Coordinator checks: pytest 1250 passed; ty and prek pass; strict build 50 of 50; 110 images identical; chaining and `sel.layers[...].remove()` tried by hand.

## [2026-12-18] decision | Values of header cells and functions in set
Owner: labels as values (header, row label, title); `None` only for empty rows and columns. A function in `set` runs on data cells, or on label cells when the selection has only those; NaN skipped by default (`na_action`); whole-cell mode on request. Follows pandas' split of `Styler.map` and `Styler.map_index`.

## [2026-12-18] done | Set takes a function of the value
`Selection.set(*, na_action="ignore", pass_cell=False, **props)`: any property may be a function, called once per cell with its value (as `DataFrame.map`); None leaves the cell unchanged; runs on body cells when the selection has any, else on the labels of header, label or title cells; `pass_cell=True` passes the one-cell selection. `Selection.values` changed: header cells give their column label at their level, row-label cells the row label, title rows their title; corner and empty cells None. New `value`, `text`, `texts`, `region`, `regions` (singulars only on one cell, else ValueError). Data-only verbs keep to body cells through `keys()`. Gallery `selections/plot_6_set_functions`. Worker: 36 new tests failed first. Coordinator checks: pytest 1289 passed; ty and prek pass; strict build 51 of 51; 110 images identical, 2 new viewed.

## [2026-12-18] done | Creative gallery section
New `examples/creative/` (owner request): hand-drawn review (sketchy outline, own `scribble` verb), marker pen (own `marker` verb; second figure chains own and built-in verbs, then restyles through `sel.layers`), sticky notes beside the table, ribbon and tab headers, a receipt with torn edges (own verb), a rain calendar (heat with colorbar, ring on one day). Public names only. Coordinator checks: pytest 1301 passed; prek passes; strict build 57 of 57; 112 images identical; 7 new viewed, values readable (the sticky-note figure leaves the right two thirds empty: a layout nit).

## [2026-12-18] finding | Survey of table libraries
`devdocs/survey-table-libraries.md`: sources with versions, a 40-row feature matrix, 19 gaps, 18 gallery ideas. Stronger: the selection engine, any artist on any selection, links between table and charts, multi-level headers, maintained (plottable has had no release since 2022). Weaker: text typography and layout (wrapping, widths, two-line cells, decimal alignment), ready-made looks (themes, text contrast), fewer cell chart types, no long-table split, figure output only. Gaps from the survey and the creative worker are roadmap ideas.

## [2026-12-18] done | Design-guideline gallery section
New `examples/design/` ("Report tables", owner request): income statement, staff survey with spanning headers, regional statistics with units and a missing-value mark, programme status, store ranking with change arrows, regression table, KPI table against targets, supplier comparison matrix; each docstring names its rules. `devdocs/table-design-guidelines.md`: rules G1-G15 with sources (Few 2012, UNECE 2009, UK Analysis Function, Remshard & Queenborough 2023, Statistics Canada, Eurostat; Schwabish 2020 unchecked). Principles only, no organization imitated. Twelve core gaps are roadmap ideas. Coordinator checks: pytest 1317 passed; prek passes; strict build 65 of 65; 119 images identical; 8 new viewed.

## [2026-12-18] done | Number formatters
Flat `mtl.fmt_number(decimals, *, sign, thousands, decimal, na_rep)` and `mtl.fmt_percent(..., scale=100)` return callables value -> str (great_tables names, pandas parameter words; flat, not a `fmt` namespace, per the flat-interface rule). True minus from `rcParams["axes.unicode_minus"]` at format time; zero after rounding has no sign. `mtl.table(..., na_rep=)` for missing body values. Decision: `Selection.set` unchanged; a formatter's `na_rep` shows in `set(text=...)` only with `na_action=None` (documented, pinned by a test), so `set` stays generic. Five design examples shortened. Coordinator checks: pytest 1358 passed; ty, prek pass; strict build 66 of 66; 127 images identical; 2 new viewed.

## [2026-12-18] done | Short text verbs
`bold(value=True)`, `italic(value=True)`, `color(value)` as functions (`textstyle.py`) and `Selection` methods; each sets one `set` property and returns the selection. Take a value, a mapping of cell values (missing key: unchanged; mappings only in these verbs, not in `set`) or a function; `bold(False)` undoes; a non-bool raises TypeError. Replaces `mtl.cell` (owner: reads badly). Verb pattern got one bullet "Shortcuts for `set`" (additive). Design examples use them.

## [2026-12-18] done | Ratings and status verbs
`ratings(sel, *, scale=5, symbols="☆★", vmin, vmax)` (whole, half or finer steps; `scale=1` gives one Harvey-ball glyph) and `status(sel, mapping, *, word=True, sep, **props)` (category -> symbol or (symbol, colour), colour on the whole text, G10), in `cellsymbols.py`. Both write cell text, not a layer: a layer makes no room until content layers exist. `icons` unchanged. Tests draw all default symbols in DejaVu Sans with warnings as errors (a ☆⯪★ case is xfail). Coordinator checks for both merges: pytest 1404 passed, 1 xfailed; ty, prek pass; strict build 68 of 68; 129 images identical; 2 new viewed.

## [2026-12-18] done | Column widths from content
With a fixed font, each data column gets at least its required width (`_sizes.required_width`), the rest of the box is shared equally (`share_width`); a set width wins; equal shares stay as before when all fit. When texts need more than the box, a `UserWarning` at draw names the widest columns (not at each layout pass: `tight_layout` measures a narrower axes first). Auto font size unchanged. Workarounds removed in `design/plot_3` and `plot_6`. Coordinator fixed the one real overflow (`chart_links/plot_1`: table axes width ratio 1 -> 1.25). Checks: pytest 1413 passed, 1 xfailed, with UserWarning as error; ty, prek pass; strict build 68 of 68; 11 of 131 images differ, viewed: design tables re-share widths, KPI bars narrower, others 1 px.

## [2026-12-18] done | Table frame
`t.frame` (`Frame`, `frame.py`): `set_title`, `add_note(side=)`, `set_source`, read `title`, `notes`, `footnotes`, `source`. Order top-down: title (bold, large, left), notes above (now stacked), grid, footnote list and notes below in order added, source last (great_tables and LaTeX threeparttable order). Frame notes, source and footnote list wrap at the drawn table width; `set_title` wraps only with `wrap=True` (one `tight_layout` pass measures before layout). `Table.add_note` unchanged. Design: `devdocs/design-table-frame.md`. All eight design examples use the frame. Coordinator checks: pytest 1436 passed, 1 xfailed; ty, prek pass; strict build 68 of 68; 5 of 131 images differ (design: source on its own line, footnotes wrap), viewed.

## [2026-12-18] decision | Fewer gallery examples
Owner approved the consolidation plan: 68 examples to about 35, each section opening with one rich example, no feature without an example; showcases keep the best design, creative and matrix tables. Runs after the report theme and content layers B1.

## [2026-12-18] done | Content layers B1
`Layer.set_in_layout`/`get_in_layout`, `get_required_width(renderer)`, `get_required_height(renderer, width)` (base: needs no room); `LayerGroup.set_in_layout` forwards. In layout: artists at `CONTENT_ZORDER` (2.51), the cells' texts hidden (per-cell flag, so texts hidden by hand keep their widths); `remove()` shows them. `TextLayer(..., in_layout=)` asks text width plus pad and 1.2 em per line; `ImageLayer(..., in_layout=)` with equal aspect asks row height x aspect. `images(..., in_layout=False)` opt-in. `set(text=)` on a content cell raises naming the layer's label. plottable raises NotImplementedError with the reason. ratings/status, icons unchanged (wait for B2). Coordinator checks: pytest 1458 passed, 1 xfailed; ty, prek pass; strict build 69 of 69; 131 images identical; 1 new viewed.

## [2026-12-18] decision | Explicit row structure
Owner: row structure should not have to live in the data. Plain index plus `indent(steps)` and `insert_title(text)` on row selections; `insert_title` adds a row above the first selected row (a group name is usually not a row of its own). Row presets renamed so `mtl.indent` is the verb. MultiIndex route stays.

## [2026-12-18] done | Report theme
`table(theme="report")`: private `_themes.Theme` and registry; public surface only `theme=` (str). Booktabs header; integers `fmt_number(0)`; floats the fewest decimals 0-2 that show every value, else 3 significant digits of the median clamped 0-2; `na_rep` en dash (`na_rep="[x]"` documented); numbers right, text left; a header cell over one column aligns like its column, wider spans centred; label column by index dtype; index names in the corner (theme only: default output unchanged, and groupby often names an index by accident). User arguments win for what they control. Decisions: no public `Theme`/`register_theme` until a second theme; en dash. Design: `devdocs/design-themes.md`. Three design examples use it: 73->67, 62->53, 59->55 code lines (project status "Due" now left-aligned, as text). Coordinator checks: pytest 1489 passed, 1 xfailed; ty, prek pass; strict build 70 of 70; 1 of 132 images differs (that one), 2 new viewed.

## [2026-12-18] decision | Row structure, first answers
On the plan in `devdocs/design-row-structure.md`: inserting rows only before styling (else RuntimeError); `insert_*` returns the new title row (as `add_*`); `indent` counts relative steps. Model (verbs, group column, row spec, builder) still open; owner wants to discuss it later.

## [2026-12-18] done | Fewer gallery examples
70 -> 36 examples (owner plan; showcases 10, not 9: design 4, creative 6). Each section opens with one rich example; mapping in `devdocs/gallery-consolidation.md`. Removed without merge: design survey, regional statistics, ranking, KPI table, creative sticky notes; their features stay in other examples. No public name used before lost its example; 26 names still have none. Content changes: `layers/plot_0_basics` span no longer covers header labels; `tables/plot_0_first_table` uses `theme="report"` and `t.frame`. Found a library bug (span over header label loses its text style), on the roadmap. Coordinator checks: pytest 1421 passed, 1 xfailed; prek passes; fresh strict build 36 of 36; 97 images, all within 4:3-3:2; viewed on contact sheets.

## [2026-12-19] decision | Table exporters live in mplbridge
mpltablelayers owns a public, versioned description of the table; the writers (HTML, Excel, Plotly `go.Table`, chartir Table node) live in mplbridge. Optional `Table.to_...()` methods import mplbridge lazily through an extra (`mpltablelayers[export]`). The core never imports mplbridge: one set of writers, one dependency direction.

## [2026-12-19] decision | Row structure: verbs
Owner chose model (a) of `devdocs/design-row-structure.md`: verbs on selections, strategy S2 (structure first: an insert after styling raises `RuntimeError`, a selection taken before an insert raises `ValueError` on use), an insert verb returns the new row (as `add_*`), `indent` counts relative steps. Names chosen by the owner: `indent`, `insert_title_row`, `insert_empty_row` (working names were `insert_title`, `insert_space`); "title row" and "empty row" are the package's existing terms, one term per concept; the position stays an argument (`where="above"`), as in `rule("above")`. The MultiIndex route stays as it is. Defaults taken for the open questions 5 to 8 are in section 6 of the design file.

## [2026-12-19] done | Row structure verbs
`indent(sel, steps=1)`, `insert_title_row(sel, text, where="above")`, `insert_empty_row(sel, where="above", height=1.0)` as functions (`structure.py`) and `Selection` methods; the work is in `_structure.py`. `table()` now resolves its arguments into `_table._Build` and draws with `_table._draw`, which an insert verb calls again for the same `Table` (old grid, fills, layout trigger and style artists removed; frame texts and the layer group move to the new grid). `Table._use` is the choke point for "styled" and for stale selections (`Selection.set`, `Layer.__init__`, `Selection.get_table`). `indent` keeps the spec and writes levels and parents into `t.spec.rows`. Not asked, decided here, for the owner to confirm: an `align_*` call blocks the insert verbs; a title row below the last data row raises (the engine has none); without a row style the first `indent` left-aligns the labels and draws index levels too; the income statement keeps `rows=mtl.title_rows`, so its picture is pixel-equal to before. Examples: `design/plot_0_financial_summary` (plain index), `rows/plot_1_row_layout` (`indent`), `rows/plot_2_title_rows` (insert verbs). Checks: `uv run pytest -q` 1524 passed, 1 xfailed (96 new in `tests/test_row_structure.py`, each seen failing on a broken source line); `uv run prek run --all-files` passed, plus `ruff check`, `ruff format --check` and `ty check src` on the untracked files; `sphinx-build -W` succeeded, 36 of 36 examples run.

## [2026-12-19] decision | Row structure: the open choices
Owner kept: `align_*` blocks inserts (aligning is styling); no title row below the last data row (a title introduces the rows below it); the first `indent` without a row style left-aligns every label; the income statement keeps `rows=mtl.title_rows` for now; plottable raises `NotImplementedError`. Changed: an inserted title is bold in every row style unless the style sets `fontweight` (was regular under `indented_rows`). New: `insert_empty_row` takes an optional `key`. No subtotal verb: the library computes no values; a total is a data row styled with `bold` and `rule`, and users who want computed rows write their own verb.

## [2026-12-19] done | Explicit row structure
`indent`, `insert_title_row` and `insert_empty_row(key=)` on a plain index (09e673a, 5dc9951); the income statement uses them and is pixel-equal to before. 1540 passed, 1 xfailed; strict docs build clean, 99 figures unchanged. Not done: a README example of the verbs (roadmap idea).

## [2026-12-19] done | Under the hood docs page
`docs/under_the_hood.md`, after Gallery in the navigation: the five levels (diagram and one paragraph each), one call traced, the z-order bands, the layer registry, and a verb of your own (`circle`, run once to check it draws). Four hand-drawn SVGs in `docs/_static/under_the_hood/`; options page with the alternatives in `tmp/under-the-hood-options.html`. Structure C and the proposed defaults taken (owner: "close and continue"). Strict docs build exit 0; page viewed in light and dark.

## [2026-12-19] done | Own-verb gallery example
`examples/layers/plot_6_own_verb.py`: a `circle` verb with `per=`, properties that are functions of the part's values, and a `zorder` band (`OUTLINE_ZORDER` by default, `FILL_ZORDER` in the second figure); public names only; linked from the Under the hood page. 1542 passed, 1 xfailed; strict docs build exit 0; both figures viewed.

## [2026-12-19] done | Content layers B2 built (in Review)
`CellContent` on offsetbox packers, font follow (also under the auto font size), `icons`/`delta_arrows(in_layout=)`; two new figures in `layers/plot_4_images_and_content` (coordinator: true minus sign there). 1565 passed, 1 xfailed; ty and prek clean; strict docs build exit 0; 101 old figures unchanged, 2 new, both viewed. Timing (50x20, Agg): plain 0.35 s, 1000 two-line cells 0.64 s (0.89 s before caching). Four questions for the owner on the item. Ideas: a `two_line` verb, `map_cells` with a `CellContent` callable.

## [2026-12-19] decision | Content layers B2: the four questions
Owner: `CellContent` stays `in_layout=True` by default (content by name; `TextLayer` and `ImageLayer` stay decoration by default). Font follow stays: box sizes relative to `rcParams["font.size"]`, `fontsize=` fixes them. After `icons`/`delta_arrows(in_layout=True)`, text keys of `set` on those cells raise instead of changing the hidden text; the live link waits for step C. New `align={"text", "edge"}` on both verbs (coordinator chose the name `align`, as the owner saw it in the question), default "text".

## [2026-12-19] done | Content layers B2
`CellContent` (7d30b34), then the owner's follow-ups: text keys of `set` raise on cells marked by `icons`/`delta_arrows(in_layout=True)` (`ha` and `fontsize` still work: placement and font follow read them at each draw), and `align={"text", "edge"}` on both verbs. 1601 passed, 1 xfailed; ty, prek clean; strict docs build exit 0; one figure changed (`layers/plot_4_images_and_content_005`, arrows now at the edge), viewed.

## [2026-12-19] decision | Selection.map
Owner: content from the cell's own value should be possible without new pattern interfaces, through a `map` on a selection that takes a function and returns the selection. Built: `Selection.map(func, na_action="ignore")`, as `Series.map`; `func` gets the cell value (labels for header and row-label cells, as `set`) and returns an offsetbox, drawn as `CellContent`, or None. Method only (coordinator): `mtl.map` would shadow the builtin; listed in `architecture.md`. New cell "Content from the cell's own value" in `layers/plot_4_images_and_content` (notes in brackets moved under the label). 1609 passed, 1 xfailed (8 new tests, 6 seen failing first); ty, prek clean; strict docs build exit 0; 103 figures unchanged, 1 new, viewed.

## [2026-12-21] decision | Functions on cells: map(pass_cell=), apply, add_content
Owner: a function on a selection acts with the verbs, so the core is select, then `map` (each cell) or `apply` (each column, row or all). `map` passes the value by default, as pandas; `pass_cell=True` passes the cell. `apply` takes `axis` as `Styler.apply` but passes a `Selection`, as `groupby().apply` passes each part. Options not taken: operator types (`Style`, `Content`), a dict of properties as result (`where(...).set(...)` and `pass_cell` cover it), `mtl.set(...)` acting on a current cell, `split("row")`, `pipe`, a declarative grammar. "We can still change things later." Decided here (coordinator): with `pass_cell`, a returned box is drawn and other results are ignored, since verbs return selections, layers or axes; a dict raises, as does a dict or box from `apply`; `apply` forwards keywords to the function, as pandas.

## [2026-12-21] done | Functions on cells
`map(pass_cell=True)`, `apply`, `add_content`, one per-cell helper in `layers.py` and one in `cellmarks.py`, a section on the Under the hood page and a figure in `layers/plot_4_images_and_content`. The clean-up is smaller than the inventory estimated: the public-names rule for verb modules rules out one shared private primitive, so `highlight_*`, `add_color_key`, `ratings`, `status`, `plot_column` and `add_badge` keep their loops. 1638 passed, 1 xfailed (25 new tests, all failing on the old source); ty, prek clean; strict docs build exit 0; the 104 old figures are identical, 1 new, viewed.

## [2026-12-21] decision | Selection.map passes missing values
Owner: skipping missing values is no good general rule, since one may want to mark them. `Selection.map` now has `na_action=None` by default, as `Series.map` (was "ignore"; unreleased, so nothing breaks). `set` and `map_cells` keep "ignore": changing them can affect existing code. So `map` and `set` differ, and the docs say so.

## [2026-12-21] decision | set and map_cells pass missing values too
Owner: match pandas in `set` and `map_cells` as in `map`; supersedes the "keep ignore" part of the entry above. Breaking against 0.2.0 (stage alpha), listed under Changed. Decided here (coordinator): a formatter without `na_rep` keeps the cell text in `set`, or `set(text=fmt_number(1))` would blank the table's `na_rep`; `map_cells` runs on the body cells only if the selection holds one, the rule of `set`, since header cells are not missing data. `bold`, `italic` and `color` follow `set`.

## [2026-12-21] decision | na_action is symmetric in set, bold, italic and color
Owner: one mental model for all. `set(na_action="ignore")` leaves the cells without a value alone, also for a fixed value (it silently had no effect there), and `bold`, `italic` and `color` take `na_action` and `pass_cell`, so `color(x, ...)` is `set(color=x, ...)` plus mappings. A mapping is looked up by the value also with `pass_cell`. `where` stays the general way to choose cells. The model: select cells, then say what happens to them. `indent` counts as "change the cells" (it moves label texts and keeps the grid); `insert_*` changes the rows and stays outside.

## [2026-12-21] done | span takes the look of the text it covers
`span` lost weight, slant and family of the cell text (the roadmap note said colour too; colour was kept already), and over a spanning header label it drew an empty text while the table's own label (z-order 3) showed on top, so in `headers/plot_2_coloured_groups` the white bold group names never appeared. Now the text, colour and font come from the text shown in the top-left cell, and such labels draw at `CONTENT_ZORDER`, under a span. Private `Table._shown_text`, one more exception in `tests/test_verb_imports.py`. 7 new test cases, all failing on the old source.

## [2026-12-21] done | The model on the start page of the docs
"Select cells, then say what happens to them", as a section with a diagram (`docs/_static/model.svg`) after the quickstart in `docs/index.md`; the Under the hood page links to it.

## [2026-12-21] decision | Package name: mpltablekit, imported as mtk
Owner: rename before 0.3.0; it is a table library now, not only layers over tables. Options not taken: keep `mpltablelayers`, `mpltables`, `mpllayertable`, `tablefig`. PyPI had no project `mpltablekit` on this day (404); its name-similarity rule is only checked at the first upload. Renamed: the package folder, imports, alias, distribution name, private `_mtk_*` attributes and `mtk-*` gids. Not renamed: the GitHub repo, the docs site and the links to them (owner steps on the roadmap), the local folder, the entries of this log, the design notes and released changelog sections, which use the old name.

## [2026-12-21] done | GitHub repo renamed to mpltablekit
Owner renamed the repo. The docs site answers at `saemeon.github.io/mpltablekit` (200); the old address gives 404. The links in README, CONTRIBUTING, `docs/conf.py`, `pyproject.toml` and the changelog use the new address. Open: the PyPI publisher (roadmap).

## [2026-12-21] decision | mpltablelayers deleted from PyPI, 0.3.0 prepared
Owner: the pending publisher for `mpltablekit` is set up and the old PyPI project is deleted, so there is no last release that points to the new name. PyPI answers 404 for `mpltablelayers`; the 0.2.0 wheel file itself still downloads (200), so an existing lock installs, but a new resolve fails. 0.3.0 is a minor release with breaking changes (alpha). Compared with 0.2.0: 28 new top-level names, none removed.

## [2026-12-21] done | Set draws through layers
Owner closed the item. `devdocs/design-content-layers.md` holds the proposal; B1 (a layer can make room for itself, `Layer.set_in_layout`) and B2 (`CellContent`) are built and in 0.3.0. `Selection.set` keeps changing the table's own cells. Step C (everything drawn as layers) stays for later.

## [2026-12-21] decision | Docs framed by the model, new tagline
Owner: the framing follows the API. Tagline "Tables for matplotlib, styled the way you select in pandas" (was "Tables for matplotlib, built from layers"): layers explain how it works, they are not the headline. The model has five steps, with inserting rows as a step of its own (owner): draw, add rows, select, act, write around the table. README, start page, diagram, gallery sections and API page follow it. The page "What is supported" is removed: it still described 0.1, and the gallery and the API page cover it; the back-end limits are in the README. Gallery: 12 sections became 9, all 105 figures are byte-identical.

## [2026-12-21] done | Two dpi bugs found before 0.3.0
Found by a downstream session that rendered its table examples with both versions. (1) Regression since 0.2.0: `align_columns`, `align_rows`, `align_below` and `align_beside` turned `pad` into pixels at the call, so a figure of 600 dpi saved at 100 dpi got six times the gap; `pad` is read at each layout again. (2) Also in 0.2.0: `add_row_axes(pad=(0, -6))` raised `LinAlgError` at some dpi, since the box had no height before the first layout; the gallery example "Charts on the cell centres" failed at 150 dpi. Check: every gallery figure made at 300 and at 1200 dpi and saved at 300 dpi agrees within 4 px, except for that example, which failed.

## [2026-12-21] decision | The pandas Styler import is removed
Owner: remove it all before 0.3.0 (option not taken: keep the import, cut the 377 lines that only tests used). `styler.py`, `_styled.py`, the docs page, the example and the extra `styler` are gone; `table` raises `TypeError` for anything but a DataFrame, with a hint. No downstream package used it (checked in the sibling repos).

## [2026-12-21] decision | Ideas sorted with the owner
Built for 0.3.0: decimal alignment, text contrast, years in the report theme, `outline(color=)`, `t.body`, real method signatures, no covered texts in vector files, four docs gaps. Dropped: image beside text, `highlight_quantile`, `map_cells(data=)`, `Table.clear_layers()`, the engine without matplotlib, a `TableSpec` constructor without pandas, `Styler.bar`. Kept as ideas: the `CellContent` fill option and point offsets, the layer-group helper with the header split, the API mini-gallery.

## [2026-12-21] decision | Names and rules of the new options
Coordinator, within the owner's choices. `align_decimals(sel, decimal=".")` is a verb, not `ha="decimal"`: the place depends on the other texts of the column, while `set` acts per cell. A text without a mark ends its first number at the mark; a dash ends there too. It shifts each text by a transform in em, measured in the table layout before the widths (`_decimals.py`). Text contrast is `color("auto")`, not a new verb: the higher WCAG contrast of white and `rcParams["text.color"]`, against the fill in the middle of the cell at the call. Years: whole numbers, all from 1900 to 2100. A text under an opaque `span` is skipped at the draw only, so sizes do not change.

## [2026-12-21] decision | One mechanism for the methods: written signatures
`tools/write_methods.py` writes the methods of `Selection` and `Table` from the functions, with full signatures in the source, since editors read source and not attributes set at import. Tests compare each signature and check that every argument arrives. A user's verb becomes a method by `mtk.Selection.name = verb`; no registration function is needed.

## [2026-12-21] decision | Small visual ideas: circle inside built, four dropped
Owner: build the circle that fits its cell, drop the rest: `sketch_params` as a keyword (`plt.rc_context({"path.sketch": ...})` works), blume's padding that changes with dpi, thinner outlines on the table's outer edge, and content column widths with the auto font size. API: `outline("circle", inside=True)`, as `add_bracket(outside=)`; `square="inside"` in `selection_transform` and `PatchLayer`.

## [2026-12-21] done | 0.3.0 released
Owner pushed `f703187` and published the GitHub release `v0.3.0`. CI (Test, Checks, Docs) and the publish run passed; PyPI serves a wheel and an sdist. The PyPI install draws a table on Python 3.11 and 3.14.

## [2026-12-21] decision | The overflow warning fires at a save or in a window
Owner: fix the false warning in the package, not in the caller. A downstream package draws once to measure, then resizes the figure; that draw warned although the saved table fits. `warn_overflow` now asks `canvas.is_saving()` or a canvas with a window (`manager` and `required_interactive_framework`). Limits: a measuring draw in a script with a GUI back end can still warn, since it looks like any other draw of the window; a browser canvas (WebAgg, ipympl) names no event loop, so it warns only at a save.

## [2026-12-21] finding | matplotlib 3.10 is the minimum
0.3.0 declared no minimum. With matplotlib 3.9 a draw raises `TypeError` (`Artist.get_figure(root=True)` is new in 3.10); 3.10.0 and 3.11 work. `pyproject.toml` now says `matplotlib>=3.10`.

## [2026-12-21] finding | Text widths do not scale with the font size
`align_decimals` measured at the base font size and scaled to the automatic one: 0.1 px off with matplotlib 3.10, 2.5 px with 3.11 (4 to 5 pt font). The groups are measured again after matplotlib has set the font size. Found by the suite on matplotlib 3.11.0, which the lock (3.10.8) does not cover. The suite on 3.10.0 passes on Python 3.11 and 3.12; on 3.14, matplotlib 3.10.0 itself fails (`copy.deepcopy(Path)` recurses).

## [2026-12-21] done | 0.3.1 released
Owner pushed `e5b48fa` and published the GitHub release `v0.3.1`. CI and the publish run passed. The PyPI install draws a table on Python 3.11 and 3.14, and refuses matplotlib 3.9.

## [2026-12-29] decision | No table exports in mpltablekit
Owner: dropped. No `Table.to_...()` methods, no `export` extra and no public table description made for exports; replaces "Other table outputs: scope" (2026-12-18) and "Table exporters live in mplbridge" (2026-12-19). Why: layers and the selection transform have no direct match in HTML or Excel, `savefig` keeps the exact look, and pandas Styler and great_tables write styled HTML or Excel. The roadmap topic is removed. What chartir would need to read a table is in mplbridge, `devdocs/design-tables.md`; its table writers (HTML, Excel and others) already exist there and are not affected. Revisit when someone needs a styled Excel file of a table.

## [2026-12-29] done | Public themes, rotated and wrapped texts, CI on two matplotlib versions
Owner: build them; brand tables in mpl-brandpacker need public themes. `Theme` (fields `header`, `rows`, `na_rep`, `fontsize`, `format_numbers`, `align_by_type`, `index_names`, `style`), `report_theme` and `register_theme(name, theme, force=False)`, named after matplotlib's colormap registry. `style(t)` counts as the table's own drawing: an insert verb removes its layers and calls it again. Without this, a function that styles a table blocks later inserts. Wrapping uses matplotlib's key `wrap`; `max_lines` is the name of Python's `textwrap`. No verb for either: `set` covers them. Cell texts are `_celltext.CellText`, which overrides matplotlib's private `Text._get_wrapped_text`; the CI job on the oldest and newest matplotlib guards it. Checks: 1795 tests; 1554 each on matplotlib 3.10.0 and 3.11.2 (blume skipped); strict docs build; the 104 existing gallery figures are pixel-identical. The suite on 3.11 found an older bug: rounding shrank the automatic font to 9 pt for 11 of 24 label lengths. Left: at 45 degrees the box around a long text is wide, so the automatic font gets small.

## [2026-12-29] done | Bars beside numbers, one colour scale, group labels over their rows, gallery cards in the API
Owner: build the four. Public names, by the coordinator:
- `data_bars(in_layout=, loc=, width=)`: the words of `icons`; the text copy is a `CellContent`, the bar stays a `PatchLayer` on a strip of the cell, so its height still follows the row. Not taken: a sub-box of a selection (a roadmap idea).
- `cmap` and `norm` on `data_bars` and `icons`, as `heat`; every group has a `mappable`. The shared object is matplotlib's own `Normalize`. Not taken: a scale class of our own, and matplotlib's `Colorizer`, which its docs call provisional.
- `RowStyle(group_props=)`, as `title_props`. None keeps the label in the first row, so existing tables do not change. A row without rows below it keeps a plain label.
- `docs/_minigallery.py` finds the examples of a verb by its method call, which sphinx-gallery does not see, and gives them to its `minigallery` directive.
Fixed on the way: `heat(norm=Normalize())` took its limits from the first value alone.
Checks: 1813 tests; 1572 each on matplotlib 3.10.0 and 3.11 (blume skipped); strict docs build; the 108 existing gallery figures are pixel-identical.

## [2026-12-29] done | Subtitle and caption, four cell charts, `two_line`, `Selection.inset`
Owner: build them from the ideas list; a sub-box is only a transform, so it is not a core change.
- `Frame.set_subtitle` and `set_title(side="below")`. The subtitle follows the title's side; a caption stands before the notes. No table number of its own: write it in the title.
- `cell_interval`, `cell_dumbbell`, `cell_hist`, `cell_donut`. `cell_interval` takes (low, high, estimate), the order of `cell_range`.
- `two_line(second)`: a text, a sequence, a mapping or a function, as the text verbs. The copy of the text has the rules of `icons(in_layout=True)`.
- `Selection.inset(width, height, loc, pad)`: names of matplotlib's `inset_axes` and `Axes.legend`. It narrows a selection as `where` does, so it has no function. The table makes no room for it.
Checks: 1851 tests; 1610 each on matplotlib 3.10.0 and 3.11 (blume skipped); strict docs build; the 108 gallery figures of the last commit are pixel-identical. Open: which new themes (drafts sent), splitting long tables, tables with a shared layout.

## [2026-12-29] done | Themes "minimal" and "striped"
Owner chose them from four drafts; not taken: "banner" (a dark header; its colour belongs in a brand package) and "grid". Both are `report_theme` with another `HeaderStyle` and a `style` function, so formats and alignment stay the same. The lines of "minimal" are cell edges, not layers: `set(visible_edges=)` changes them, and a long table gets no extra artists. The stripes start again below a title or an empty row. Both make body and title rows 1.3 times as high, unless the row style sets a height.

## [2026-12-29] done | 0.4.0 prepared
Changelog dated. No public name or parameter of 0.3.1 is gone or moved (signatures compared; `RowStyle.group_props` moved to the end, since it shifted two positional fields). The built wheel draws tables on Python 3.11 with matplotlib 3.10.0 and on 3.14 with 3.11.2. Checks: 1862 tests; 1621 each on the oldest and newest matplotlib; strict docs build. Left for the owner: push, then the GitHub release `v0.4.0`. After it: the table extra in mpl-brandpacker.

## [2026-12-29] done | 0.4.0 released
Owner pushed `0d21c95` and published the GitHub release `v0.4.0`. CI (Test with the new matplotlib job, Checks, Docs) and the publish run passed. The PyPI install draws tables on Python 3.11 and 3.14 (matplotlib 3.11.2).

## [2026-12-29] done | No package depends on mpltablelayers any more
The one package that did moved to mpltablekit on 2026-12-21, and no `pyproject.toml` in the owner's repos names the old package. Its table and export tests also pass with 0.4.0 (832 passed with 0.3.1 and with 0.4.0).

## [2026-12-29] decision | `spare_width` and `min_col_width` on `table`
Owner: the rule for who gets the width that is left over belongs here, not in a package built on this one; in versions: the row labels, all data columns equally, or the wrapped texts. `spare_width="columns"` is the old rule and the default. "labels" and "wrapped" size the columns by their texts (`_sizes._content_widths`): needs first, then `min_col_width` and the empty columns in the same proportion (else a tight table loses its gaps), then wrapped texts until they fit on one line, then the columns that take the rest. A wrapped text therefore breaks only if it has no room; with its longest word as the only need, its column would be as narrow as that word. A spanning header label counts over all its columns, for "spancell" and "blank". Not taken: a field of `Theme`; `min_col_width` for "columns", where sharing already makes the narrowest column as wide as it can be. `TableSpec.empty_cols` holds data positions; the drawn ones are in `Sizes.empty_cols`.

## [2026-12-29] done | 0.5.0 prepared
Changelog dated; only additions to the public interface. Checks: 1886 tests; 1644 each on matplotlib 3.10.0 (Python 3.11) and on the newest (Python 3.14); strict docs build; the 114 gallery figures of 0.4.0 are pixel-identical. Left for the owner: push `main`, then the GitHub release `v0.5.0`.

## [2026-12-29] decision | `spare_width` takes a list
Owner: the versions should combine, e.g. the wrapped texts if there are any, else the row labels. A sequence, tried in order, as matplotlib's font families: `["wrapped", "labels"]`. Not taken: a string such as "wrapped|labels", which needs a syntax of its own. The choice is made at each layout, so it follows a text that wraps later. In 0.5.0, before its release.
Checks: 1891 tests; 1649 each on matplotlib 3.10.0 and the newest; strict docs build; the 114 gallery figures of 0.4.0 are pixel-identical.

## [2026-12-29] decision | The frame is drawn by mplfigurekit
Owner: move the frame onto the kit. `mplfigurekit.Frame` (0.2) stands behind `t.frame`; the interface stays. Out: the stack of texts, its weak registry and the wrapping text in `layers.py` (164 lines); `frame.py` grew by 96. `footnotes.py` keeps the marks, which the kit does not have. Not taken: `Theme.panel`, which follows the axes and not the table.
Changed for users: `get_text()` has no line breaks of the wrapping, and a frame text is removed through its layer, since the kit gives its texts no `remove`.

## [2026-12-29] done | Faults found by copying real tables
Fixed, each with a test that failed before: the empty strip after the first layout of a table with footnotes (also the wrong first draw), one mark for a label over several columns, the mark after the last line, `color("auto")` on row labels, the pad of `span`. Open: `set(edgecolor=)` under a `HeaderStyle` draws nothing, `rule` reaches past its cells by half its width.
Checks: 1908 tests on Python 3.11 with matplotlib 3.10.0; on Python 3.14 with matplotlib 3.11.2, 1900 pass and 8 fail, the same 8 as before; strict docs build; of 115 gallery figures, 113 are pixel-identical and 2 lost the empty strip (`cells/plot_5`). `uv.lock` waits for mplfigurekit 0.2 on PyPI.

## [2026-12-29] done | rule ends at the edges of its cells
matplotlib's default cap, "projecting", added half the line width at each end; the rules of a header style were "butt" already. 25 of the 115 gallery figures change, only by the ends of their rules (a build without this change differs in none).

## [2026-12-29] done | No light line between filled cells
Two cells gave their common edge as 351.49999999999994 and 351.5 pixels, and snapping took them apart. The fills round their corners to a millionth of a pixel. It was not rare: 2 of 35 tables with random column widths showed it.

## [2026-12-29] decision | An edge property on hidden edges warns, and does not show them
A header style hides the edges of all cells, so `set(edgecolor=...)` drew nothing and said nothing. Showing them would change the pictures of code that sets, e.g., `linewidth` on a whole styled table, and overrule an explicit `visible_edges=""`. The warning names both ways out: `visible_edges="closed"` and `outline`.

## [2026-12-29] revisit | The texts of the frame can be removed again
mplfigurekit mended `remove` of a text of its `Frame` before 0.2, so `t.frame.title.artist.remove()` works as in 0.5.

## [2026-12-29] decision | Cell texts with parts, on RichText of the kit
Owner: solve two looks in one cell text generically, with the kit. `CellText` is a subclass of `mplfigurekit.RichText`, and `set(text=)` takes its list of parts. Only a text with looks takes the kit's path, so plain texts stay as they were: all 115 gallery figures are pixel-identical. Ours: the cut by `max_lines`, whose ellipsis has the look of the word it cuts, and the footnote mark at the kit's box of the last line. `icons` and `delta_arrows` with `in_layout=True` copy the text and refuse parts. Not taken: markup in the string, and parts for footnotes, brackets and annotations.

## [2026-12-29] decision | Cell padding on each side
Owner: `pad_left`, `pad_right`, `pad_top`, `pad_bottom` in em. Keys and not a tuple, so that one side changes and the others stay; `pad` keeps its meaning (left and right) and, set later, replaces both. A pad above or below is the space to the edge, not an addition: a line counts for one em, so pads of 0.1 em give the base row height of 1.2 em, and smaller ones change nothing. A centred text stands in the middle of the room that is left. All earlier gallery figures are pixel-identical.

## [2026-12-29] done | Turned texts with parts, and the tests on the newest versions
mplfigurekit 0.2 turns a `RichText`, so turned header cells and group labels take parts. Its `get_lines()` gives the upright box around a turned line, so `extra_height` measures the first line level. The footnote mark of a turned text stands at the end of the last line, on the side away from the lines before: right at 90 degrees, left at 270.

## [2026-12-29] finding | Eight tests failed on the newest versions, all by the tests
Six compared nested lists with `pytest.approx`, which pytest 9.2 (2026-10-27) refuses. One asserted that `bool()` of a `pd.col` expression is True; pandas 3.1 (2026-10-22) raises. One allowed half a pixel for a cut text in blume, and matplotlib 3.11 gives 0.504. No package code was wrong. CI did not show the first seven, since the lock file holds pytest 9.0.2 and pandas 3.0.1.

## [2026-12-29] done | 0.6.0 prepared
Changelog dated; no public name or parameter of 0.5.0 is gone or changed (signatures compared). `uv.lock` holds mplfigurekit 0.2.0 from PyPI. Checks: 2039 tests; 1742 each without blume and plottable on matplotlib 3.10.0 (Python 3.11) and on the newest (Python 3.14); strict docs build; the built wheel draws a table on both. 26 of the 115 gallery figures of 0.5.0 differ: 24 by a few pixels at rule ends, 2 by the layout of tables with footnotes. Left for the owner: push `main`, then the GitHub release `v0.6.0`.

## [2026-12-29] done | 0.6.0 released
Owner pushed `70a5c8f` and published the GitHub release `v0.6.0`. CI (Test, Checks, Docs) and the publish run passed. The PyPI install draws a table on Python 3.11 with matplotlib 3.10.0 and on 3.14 with 3.11.2, both with mplfigurekit 0.2.0.
