# Survey of table libraries (2026-12-18)

What other table libraries offer, and what mpltablelayers should cover or take ideas from. Claims about mpltablelayers were checked against `src/` on branch `claude/busy-keller-e093fc` (commit `eaebe92`). Claims about other libraries come from their code (blume, plottable: `.venv`) or their docs (URLs below). An item marked [U] was not checked on a page or in code.

## 1. Sources

| Library | Draws with | Version (date) | URL | Status |
|---|---|---|---|---|
| matplotlib `Table` | matplotlib | 3.11.2 (2026-09-11); 3.10.8 in our `.venv` | https://matplotlib.org/stable/api/table_api.html | maintained; one gallery example (`misc/table_demo`) |
| blume | matplotlib (fork of `matplotlib.table`) | 0.2.7 (2024-11-02) | https://github.com/swfiua/blume | repo active (push 2026-12-02); table module unchanged in scope |
| plottable | matplotlib | 0.1.5 (2022-11-13) | https://github.com/znstrider/plottable, https://plottable.readthedocs.io | no release since 2022; fork ant1j/plottable (2025, unreleased) adds rich-text cells and a footer |
| tabloom | matplotlib (`matplotlib.table` wrapper) | 0.1.0 (2026-10-18) | https://github.com/michalszc/tabloom | new, 1 star; tables plus PDF reports |
| dataframe_image | matplotlib converter (`table_conversion="matplotlib"`) | 0.2.7 (2025-01-30) | https://github.com/dexplo/dataframe_image | maintained; reads a Styler's HTML/CSS |
| matplotlib-table (mpltable) | matplotlib | 0.0.3 (2023-05-05) | https://github.com/dmoggles/matplotlib_table | dormant |
| mpl-table | matplotlib | 0.1.6 (2022-01-06) | https://github.com/geo7/mpl_table | dormant |
| great_tables (reference only) | HTML; images via browser or gridwell | 1.3.0 (2026-12-08) | https://posit-dev.github.io/great-tables/reference/ | very active |
| R gt + gtExtras (reference only) | HTML, LaTeX, RTF, Word, grid | gt 1.4.0 (2026-10-15), gtExtras 0.6.2 (2026-01-17) | https://gt.rstudio.com/reference/, https://jthomasmock.github.io/gtExtras/reference/ | active |
| R flextable (reference only) | Word, PowerPoint, HTML, Typst, grid | 0.10.5 (2026-11-19) | https://davidgohel.github.io/flextable/reference/ | active |
| pandas Styler (reference only) | HTML, LaTeX, Typst, Excel | pandas 3.1.2 (2026-11-30) | https://pandas.pydata.org/docs/reference/style.html | active |

Checked and not a matplotlib table library: great_tables (`_export.py` has no matplotlib path), gt-extras (Python, HTML), gridwell (Rust), greater-tables, tytable, df2img (plotly), TableViz, tableplot, plotnine (no table geom), mplsoccer, soccerplots, sportypy. Rich-text helpers that matter for cell text: highlight_text 0.2 (dormant), flexitext 0.4.0 (2025-01).

Finding: no Python package brings the gt/gtExtras feature set (spanners, row groups, footnotes, cell charts, themes) to matplotlib. plottable is the only feature-rich one, and it is unmaintained.

## 2. Feature matrix

Cells: **yes** / **partly** / **no**, then how. "Others" = tabloom, dataframe_image, matplotlib-table, mpl-table. "gt" = great_tables, R gt and gtExtras together.

| Feature | matplotlib `Table` | blume | plottable | Others | gt (ref.) | flextable (ref.) | Styler (ref.) | mpltablelayers |
|---|---|---|---|---|---|---|---|---|
| Column definitions | no | no | yes: `ColumnDefinition` (title, width, textprops, formatter, cmap, text_cmap, group, plot_fn, border) | partly: tabloom widths, alignment | yes: `cols_*` | yes: per-part functions | partly: `subset=` per call | partly, by design: a selection plus verbs per column (`t.loc[:, "x"].set(...)`), `formats=`; no single column object |
| Formatters | no (strings only) | no | yes: format string or callable; `decimal_to_percent`, `tickcross`, `signed_integer` | partly | yes: ~30 `fmt_*` (number, percent, currency, SI, date, duration, units, markdown, flag, icon, image) | yes: `colformat_*`, `fmt_*` | yes: `format`, `format_index`, `relabel_index` | partly: `formats=` (format string or callable per column), Styler formats; no built-in library of formatters |
| Missing / zero substitution | no | no | no | no | yes: `sub_missing`, `sub_zero`, `sub_small_vals` | partly | partly: `na_rep` | partly: missing values stay empty; a callable in `formats` covers the rest |
| Cell plots (own function) | no | no | yes: `plot_fn(ax, val, **plot_kw)` on an inset axes | no | partly: nanoplots, gtExtras `gt_plt_*` (fixed types) | yes: `gg_chunk`, `plot_chunk` | no | yes: `Table.plot(col, fn)`, `add_axes` over any selection (also a span or a whole row/column), `add_row_axes`, `add_column_axes` |
| Built-in cell charts | no | no | partly: `bar`, `percentile_bars`, `percentile_stars`, `progress_donut` | no | yes: line, bar, boxplot nanoplots; gtExtras bar, bar_pct, bar_stack, bullet, conf_int, dist, dot, dumbbell, percentile, point, sparkline, winloss | partly: `minibar`, `linerange` | partly: `bar` | yes: `cell_bar`, `cell_sparkline`, `cell_dot`, `cell_range`, `cell_winloss`, `cell_bullet`; `data_bars` as a layer |
| Images in cells | no | no | yes: `image`, `circled_image`, `monochrome_image` | no | yes: `fmt_image`, `fmt_flag`, gtExtras `gt_img_rows`, `gt_img_circle`, `img_header` | yes: `as_image`, `colformat_image` | no | yes: `images` (by value: dict, Series or callable), `ImageLayer`; no circle crop, no image beside a text (always centred; ROADMAP idea) |
| Icons | partly: unicode text | partly | partly: unicode formatters | no | yes: `fmt_icon` (Font Awesome), `gt_fa_*` | no | no | yes: `icons` (thresholds to glyphs), `delta_arrows`, `add_badge` |
| Colormap on fill | partly: `cellColours` by hand | partly | yes: `cmap`, `normed_cmap` | partly: dataframe_image reads gradients, mpl-table per-row rules | yes: `data_color` (numeric, bin, factor palettes) | partly: `bg` with a function | yes: `background_gradient` | yes: `heat` (by all, row, column; `norm`; `colorbar=`) |
| Colormap on text / auto contrast | no | no | yes: `text_cmap`, `autoset_fontcolors` | no | yes: `data_color` sets contrasting text [U] | partly | yes: `text_gradient` | no: text colour by value waits for `set` with callables (in progress); no auto contrast over `heat` |
| Bars in cells | no | no | yes: `bar`, `percentile_bars` | no | yes: gtExtras `gt_plt_bar*`, nanoplot bars | yes: `minibar` | yes: `bar` (CSS gradient) | yes: `data_bars` (shared scale, negatives, zero line), `cell_bar` |
| Progress donuts | no | no | yes: `progress_donut` | no | no | no | no | no: possible with `Table.plot` and an own function (gallery only) |
| Ratings / stars | no | no | yes: `percentile_stars` | no | yes: `gt_fa_rating` | no | no | partly: glyphs through `formats=` (checked: `"★" * v` draws); no rating verb |
| Sparklines | no | no | no (own `plot_fn`) | no | yes: nanoplots, `gt_plt_sparkline` | partly | no | yes: `cell_sparkline`, `cell_winloss` |
| Reference line / band in cell charts | no | no | no | no | yes: nanoplot `reference_line`, `reference_area` | no | no | partly: own function in `Table.plot`; `cell_bullet` has ranges |
| Row grouping | no | no | no | no | yes: `tab_row_group`, `tab_stub`, `tab_stub_indent` | yes: `as_grouped_data` | partly: MultiIndex rowspans | yes: `title_rows`, `indented_rows`, `label_columns` from a row MultiIndex; `t.titles`; brackets beside groups |
| Summary rows (subtotal, total) | no | no | no | no | yes: `summary_rows`, `grand_summary_rows` | yes: `tabulator`, footer rows | partly: `concat` | partly: a total row is a data row (computed in pandas), styled with `rule("above")` and `set`; no summary verb |
| Column groups (spanners) | no | no | yes: `group=` (one level) | partly: dataframe_image reads colspans | yes: `tab_spanner` (nested), `tab_spanner_delim` | yes: `add_header_row`, `separate_header` | partly: MultiIndex | yes: header levels from a column MultiIndex, any depth; expanders (`expand_periods`, `expand_split`, ...), break rules; presets `booktabs`, `boxed`, `grouped` |
| Merged body cells | no | no | no | no | partly: `cols_merge*` (text, not cells) | yes: `merge_v`, `merge_h`, `merge_at` | no | yes: `span` over any rectangle |
| Title, subtitle | no | no | no | partly: tabloom, mpltable | yes: `tab_header` | yes: `set_caption` | yes: `set_caption` | partly: `add_note(side="above")`, or `ax.set_title`; no title/subtitle pair |
| Footers / source notes | no | no | partly: `footer_divider` only | partly: mpltable title at bottom | yes: `tab_source_note` | yes: `add_footer_lines` | no | yes: `add_note` (below or above, left or right) |
| Footnotes with marks | no | no | no | no | yes: `tab_footnote`, `opt_footnote_marks` | yes: `footnote` | no | yes: `add_footnote` (marks per cell, list below) |
| Borders and rules | partly: `edges`, `visible_edges` | partly | yes: dividers, `border` | yes: mpltable separators | yes: `tab_style`, `opt_table_lines` | yes: `hline`, `vline`, `border_*` | partly: CSS | yes: `rule`, `outline` (box, round, ellipse, circle; per cell, block, box, region), `set(visible_edges=)` |
| Highlight rules (max, min, between, null) | no | no | no | partly: mpl-table | partly: `tab_style` with locations | partly | yes: `highlight_*`, `highlight_quantile` | yes: `highlight_max`, `_min`, `_between`, `_null`; `Selection.where` with any condition; no `highlight_quantile` |
| Zebra stripes | no | no | yes: `even_row_color`, `odd_row_color` | no | yes: `opt_row_striping` | yes: `theme_zebra` | partly | yes: `t.rows[::2].set(facecolor=...)` (gallery `rows/plot_zebra_stripes`); no option |
| Themes / presets | no | no | no | partly: tabloom 3 colour themes | yes: `opt_stylize`, `Theme`; gtExtras 8 themes (538, ESPN, NYT, Guardian, ...) | yes: 10 `theme_*` (booktabs, APA, vanilla, zebra, box, ...) | no | partly: header presets and row presets; no whole-table theme (ROADMAP idea "style sheets") |
| Autosizing: font | yes: `auto_set_font_size` (shrink) | yes: shrink and grow | no | no | n/a (HTML) | n/a | n/a | yes: back end's auto font size (off with `fontsize=`) |
| Autosizing: column widths | partly: `auto_set_column_width` | partly | no: factor of default width | yes: tabloom, dataframe_image measure texts | n/a | yes: `autofit`, `fit_to_width` | n/a | partly: label columns fit their texts; `set(width=)` in em; data columns share the rest equally (ROADMAP idea: content-aware widths) |
| Row heights | partly: `scale` | partly: required height | no | no | n/a | yes: `height`, `hrule` | n/a | yes: `set(height=)`, rows grow for multi-line text; rotated text does not grow its row (checked) |
| Text wrapping / truncation | no (no line breaks) | partly: multi-line text | no | partly: dataframe_image wraps widest columns | yes (HTML) | yes (Word) | n/a | partly: `\n` in a text grows the row; no automatic wrap or ellipsis (ROADMAP idea) |
| Rich text (bold part, two lines, sub/sup) | partly: mathtext | partly | no (ant1j fork: yes) | no | yes: `fmt_markdown`, `cols_merge`, gtExtras `gt_merge_stack` | yes: `as_paragraph` chunks | partly: HTML | partly: mathtext (`tables/plot_2_mathtext`); two-line cells wait for `CellContent` (design-content-layers B2) |
| Decimal alignment | no | no | no | no | yes: `cols_align_decimal` | no | no | no: `ha` only |
| Rotated column labels | partly | partly | no | no | yes: `cols_label_rotate` | yes: `rotate` | no | partly: `set(rotation=90)` works; the row height must be set by hand |
| Hyperlinks | partly: `Text.set_url` (SVG, PDF) | partly | no | no | yes: `fmt_url` | yes: `hyperlink_text` | partly | partly: `set(url=...)` reaches the SVG (checked); undocumented |
| Table linked to charts | partly: `loc` near an axes | no | no | no | no | partly: patchwork | no | yes: `align_columns`, `align_rows`, `align_below`, `align_beside`, `add_connection`, `add_color_key`, chart rows |
| Brackets, badges, annotations | no | no | no | no | no | no | no | yes: `add_bracket`, `add_badge`, `annotate` |
| Own drawing on cells (extension) | partly: cell coordinates by hand | partly | partly: subplot cells | no | no | partly: `compose` | yes: `apply`, `map` (CSS) | yes: `Selection.transform` puts any artist on cells; base layers; verb pattern for own verbs |
| Selection by label, condition, level | partly: `(row, col)` index | partly | partly: by column name, row index | no | yes: `cells_body(columns=, rows=)` with expressions | yes: `i=`, `j=` formulas | yes: `subset=` (IndexSlice) | yes: `loc`, `iloc`, `cells`, `rows`, `header`, `labels`, `titles`, masks, functions, `pd.col`; `\|`, `&`, `-`, `where` |
| Sorting | no | no | no | no | partly: interactive | no | no | no: sort in pandas before; out of scope |
| Pagination / split long tables | no | no | no | partly: tabloom PDF pages with repeated header | yes: `gt_split`; gtExtras `gt_double_table` | yes: `paginate`, `split_columns` | no | no (ROADMAP idea: side-by-side panels or several figures) |
| Interactivity | no | partly: blume is an interactive (asyncio) framework | no | no | yes: `opt_interactive` (sort, search, pages) | no | partly: tooltips, sticky | no |
| Export | figure only | figure only | figure only | figure; tabloom PDF report | HTML, PNG, LaTeX, Markdown, RTF, Word | Word, PowerPoint, HTML, Typst, image | HTML, LaTeX, Typst, Excel | figure (PNG, PDF, SVG, PGF); other outputs are a ROADMAP topic |
| Import from Styler | no | no | no | yes: dataframe_image (fills, text colour, align) | no | no | n/a | yes: `read_styler` (fills, weight, style, colour, alignment, formats, hidden rows and columns) |
| Back ends | — | — | — | — | — | — | — | matplotlib, blume; layers on a plottable table through `Table.wrap` |

## 3. Gaps in mpltablelayers and how the core could cover them

Effort: S (under a day), M (1–3 days), L (a week or more). "Gallery only" means: the core already does it; an example shows how.

| # | Gap | Proposal | Kind | Effort | Gallery only? |
|---|---|---|---|---|---|
| 1 | Text colour by value, and auto contrast over fills | `set(color=fn)` (in progress) gives colour by value. Add a verb `contrast_text(sel, light="white", dark="0.15", threshold=...)` that reads the drawn fill under each cell (cell fill, `shade`, `heat` layers) and sets the text colour; or `heat(..., text=True)`. | verb on existing layers | S–M | no |
| 2 | Whole-table themes | Style sheets as in the ROADMAP idea: a named set of `set` calls, header style, row style and layers (rules, zebra). Start as plain functions `theme(t)` in the gallery (e.g. "newspaper", "booktabs report", "dark"), then decide the object. | core (later) | M | first as gallery |
| 3 | Summary rows (subtotal, grand total) | A pandas helper is out of scope; the look is not. Gallery: compute totals in pandas, add them as rows, style with `rule("above")`, `set(fontweight="bold")`, `title_rows` for groups. If it repeats, a verb `style_total(sel)` is not worth it; keep as gallery. | gallery | S | yes |
| 4 | Two-line and mixed-style cells (value over delta, bold name plus muted detail) | `CellContent` on offsetbox packers, as decided (design-content-layers B2). It also covers image beside text and gt's `cols_merge`, `gt_merge_stack`. | core (decided) | M | no |
| 5 | Text wrapping and truncation in fixed-width columns | `set(wrap=True)` or `set(maxwidth=..., ellipsis=True)` applied at layout time: break the text at the column width in the size pass (`_sizes.py`), so the row grows. | core | M | no |
| 6 | Content-aware data column widths | In `_sizes.py`: measure header and body texts as label columns are measured; `set(width="auto")` per column. Many tables look cramped or loose today. | core | M | no |
| 7 | Splitting a long table (pages, side-by-side halves with repeated header) | A function `split(df, n)` is pandas; the layout part is placing several tables with a shared column layout. Ties to the ROADMAP idea "tables that share a layout". Gallery first: two tables side by side from `df.iloc` halves, same `set(width=)`. | gallery, later core | S (gallery), L (core) | first as gallery |
| 8 | Progress donuts, percentile bars, star ratings, dumbbell, confidence intervals, distributions as `cell_*` | New `cell_donut`, `cell_rating`, `cell_dumbbell`, `cell_interval`, `cell_hist` painters for `Table.plot`; each 20–40 lines on an axes. A rating could also be a layer (glyphs in a `TextLayer`) to keep it vector text. | verbs on existing layers | S each | could be gallery with own functions first |
| 9 | Reference lines and bands in cell charts (normal range, target) | A `reference=` (value or (low, high)) option in `cell_sparkline`, `cell_bar`, `cell_dot`; or `add_column_axes` and one shared band across the column. | verb option | S | partly gallery |
| 10 | Shared scales and legends across verbs | The ROADMAP idea: one `Normalize` and colormap for `heat`, `data_bars`, `icons`, `cell_bar`, with one colour key. gt's `data_color` with bins and factors also suggests `heat` for categories (`cmap` as a dict). | core | M | no |
| 11 | Circle-cropped images, image beside text | `images(..., clip="circle")` with a `clip_path` in the cell; `loc=` as `icons` has (ROADMAP idea). | verb option | S | no |
| 12 | Title and subtitle block | `add_title(t, title, subtitle=None)` as two `TextLayer`s above the header, or `add_note(side="above")` twice in the gallery. | verb or gallery | S | maybe gallery only |
| 13 | Decimal alignment | `set(ha="decimal")` is not in matplotlib; a layout pass that pads texts to align at the point, or right-align with a fixed number of decimals (gallery). | core | M | first gallery (right align plus fixed decimals) |
| 14 | Rotated header labels | Make the row grow for rotated text in the size pass (height from the text's rotated extent). | core, small | S | no |
| 15 | `highlight_quantile` | Same family as `highlight_between`, with pandas' quantile names. | verb | S | no |
| 16 | Zebra option | Gallery shows it. An option is not needed: `t.rows[::2].set(facecolor=...)` is the engine's point. | gallery | — | yes |
| 17 | Hyperlinks | Document `set(url=)` in `Selection.set`. | docs | S | no |
| 18 | Formatter library (percent, signed, SI, compact, duration) | Out of scope as a library; Python formats and callables do it. A gallery example "formats" with callables (signed, SI, tick/cross) is enough. | gallery | S | yes |
| 19 | Sorting, interactivity, HTML export | Out of scope for a matplotlib figure. Export is the ROADMAP topic "Other table outputs". | out of scope | — | — |

## 4. Gallery examples worth recreating in our style

The idea only, with made-up neutral data. "Works today" means: only public names, no new core. Checked against the public API listed in `__init__.py`; not yet run as examples.

| # | Example idea (source of the idea) | Core parts | Works today |
|---|---|---|---|
| 1 | League table: team crests, form strip of the last five games, points bar, rank change arrow (plottable "Bohndesliga", gtExtras) | `images`, `Table.plot` with `cell_winloss`, `data_bars`, `delta_arrows`, `rule("above")` for the relegation line, `add_bracket` for promotion places | yes (crests drawn as made-up shapes or generated arrays) |
| 2 | Forecast table: chance of each outcome as heat, auto-contrast text, spanner "Chance of" (plottable WWC) | header levels, `heat`, text colour by value | partly: contrast needs gap 1 (or `set(color=fn)` once callables land) |
| 3 | Monthly returns calendar: months by years, diverging colours, column totals (great_tables S&P calendar) | `heat(norm=TwoSlopeNorm)`, `colorbar=`, `rule`, `highlight_max`/`_min` with `outline` | yes |
| 4 | Lab results: each test with a sparkline and its normal range band, out-of-range values marked (great_tables lab nanoplots) | `Table.plot` with own function drawing `axhspan`, `Selection.where`, `outline`, `add_footnote` | yes (band in own function) |
| 5 | Regression table: coefficients, standard errors in brackets, confidence interval plot per row, significance footnote (gtExtras `gt_plt_conf_int`, flextable model tables) | `formats`, `Table.plot` with `cell_range` on a shared axis, `add_column_axes` for one axis across rows, `add_footnote` | yes |
| 6 | "Table 1" of a study: grouped rows (age, sex, region), n (%) per arm, spanner over arms, header N per arm, source note (gt clinical example) | `title_rows` or `indented_rows`, header levels, `add_note`, `booktabs` | yes |
| 7 | Theme showcase: one small table in four looks (newspaper, booktabs report, boxed spreadsheet, dark) (gtExtras themes, flextable themes) | header presets, `set`, `shade`, `rule`, own theme functions | yes (themes as plain functions) |
| 8 | Correlation lower triangle with rotated labels and circles (great_tables supercar example) | `Selection.where` on a triangle mask, `heat` or `PatchLayer` circles, `set(rotation=)` with `set(height=)` | yes (rotation needs manual height) |
| 9 | Grouped sales with subtotals and a grand total (great_tables Oceania, gt `summary_rows`) | totals in pandas, `title_rows`, `rule("above")`, `set(fontweight="bold")`, `add_bracket` | yes |
| 10 | Product ratings: stars, review count bar, price, "new" badge (gtExtras `gt_fa_rating`) | `formats` with star glyphs, `data_bars`, `add_badge`, `highlight_max` | yes |
| 11 | Project status board: progress donuts, status icons, owner, due-date colour (plottable donuts) | `Table.plot` with own donut function, `icons`, `heat` on days left | yes (own donut function) |
| 12 | Before and after: dumbbell per row on one shared axis across the column (gtExtras `gt_plt_dumbbell`) | `add_column_axes` over the column, one plot for all rows, `align_rows` | yes |
| 13 | Distribution per group: small histogram or box per row with shared x (great_tables boxplot nanoplot, gtExtras `gt_plt_dist`) | `Table.plot` with `sharex=True`, own `hist` function | yes |
| 14 | Long table split into two side-by-side halves with one header style (gtExtras `gt_double_table`) | two `mtl.table` calls on two axes, same `set(width=)`, `align_rows` to the same rows | yes |
| 15 | Weather by city and month with icons and a temperature range per row (great_tables Gibraltar weather) | `icons` or `images`, `cell_range`, `heat` | yes |
| 16 | Values over many orders of magnitude: log colour scale and SI formatting (great_tables half-lives) | `heat(norm=LogNorm)`, `formats` with a callable | yes |
| 17 | Merged identifier cells down a column (flextable `merge_v`) | `span` over runs of equal values, found with `Selection.where` or pandas `ne(shift)` | yes |
| 18 | Two-line cells: value over a muted change | — | no: needs `CellContent` (gap 4) |

## 5. Judgement

Stronger than every matplotlib table library and, in places, than gt:
- The selection engine: pandas keys, conditions, header and label levels, set operations, and one `per=` rule. No other library selects cells this way; gt's `cells_body(rows=...)` comes closest.
- Any matplotlib artist on any selection: `Selection.transform`, base layers and own verbs. plottable has subplot cells only; HTML libraries cannot do this at all.
- Links between table and charts: `align_*`, `add_connection`, `add_color_key`, axes over rows or columns. No library in the survey does this.
- Multi-level headers with expanders and break rules, brackets, badges, footnotes, spans over any rectangle, and a Styler import. plottable has one level of column groups and no footnotes.
- It is maintained and has a gallery; plottable, the only rich competitor on matplotlib, has had no release since 2022.

Weaker:
- Typography and layout of text: no wrapping, no content-aware data column widths, no two-line or mixed-style cells, no decimal alignment, rotated labels need a manual height. gt and flextable are far ahead here; this is where tables look finished.
- Ready-made looks: no whole-table themes and no automatic text contrast; plottable (`autoset_fontcolors`, row colours) and gtExtras (8 themes) win on the first result.
- Fewer ready chart types in cells than gtExtras (donut, rating, dumbbell, interval, distribution), though `Table.plot` takes any function.
- Long tables: no pagination or split.
- Output is a figure only; no HTML, LaTeX or Word export (planned topic).

## 6. URLs read (by the survey's two researchers and this worker)

matplotlib table API and gallery; plottable docs (table, column_definition, plots, formatters, font notebooks) and repo; great_tables reference, `fmt_nanoplot`, examples and `_export.py`; gt and gtExtras reference indexes and CRAN pages; flextable reference and book; pandas Styler reference; PyPI JSON and GitHub repos of blume, tabloom, dataframe_image (and `converter/matplotlib_table.py`), matplotlib-table, mpl-table, highlight_text, pyfonts, mplsoccer, soccerplots, sportypy, gt-extras, gridwell, tytable, df2img, TableViz, tableplot, greater-tables, plotnine; plottable forks (ant1j, ddevetak, Zahgon, Rhythmic-Ocean). Lists of function names came from a summarising fetch tool, so a few names may be missing.
