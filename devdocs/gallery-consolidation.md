# Gallery consolidation (2026-12-18)

Roadmap item "Fewer gallery examples": 70 examples to 36. Each section opens with one rich example; no public name that an example used before is unused after (check: `tmp/coverage.py`, lists before and after in the hand-over note).

Method: the kept file is moved with `git mv` to its new name and the merged files' figures become later `# %%` cells of it; merged-away files are removed with `git rm`. "Keeps" names what of the old example the new one still shows.

Deviation from the approved plan: Showcases 18 -> 10, not 9 (design 4, creative 6); total 36, not 35. The four matrices and calendars of the layers section become two files of the creative section.

## Tables 7 -> 3

| Old | New | Keeps |
|---|---|---|
| `tables/plot_0_first_table` | `tables/plot_0_first_table` | opener, made richer: `theme="report"`, `formats` with `fmt_percent`, `t.frame` title and source, `bold`; then the defaults (second figure) |
| `tables/plot_1_formats_and_artists` | `tables/plot_1_formats` | `formats` dict and function, `t.rows[...]`, `t.artists` recoloured |
| `tables/plot_2_mathtext` | `tables/plot_1_formats` | mathtext in cells |
| `tables/plot_4_number_formats` | `tables/plot_1_formats` (kept file) | `fmt_number`, `fmt_percent`, `na_rep`, precision per row with `set(text=)` |
| `tables/plot_5_report_theme` | `tables/plot_1_formats` | report theme before and after, index name in the corner |
| `tables/plot_3_sizes` | `tables/plot_2_sizes_and_panels` (kept file) | sizes in em, line breaks, `bbox`, `label_width`, `set(height=, width=)` |
| `tables/plot_small_multiples` | `tables/plot_2_sizes_and_panels` | a grid of tables, `heat` with a shared `Normalize`, `edges="open"` |

## Selections 8 -> 3

| Old | New | Keeps |
|---|---|---|
| `selections/plot_0_three_selectors` | `selections/plot_0_selectors_and_keys` (kept file) | `loc`, `iloc`, `cells`, title and empty rows, `empty_cols`, `transform` per cell and of the box |
| `selections/plot_1_loc_keys` | `selections/plot_0_selectors_and_keys` | tuples, partial keys, masks, repeated keys, `Selection.one()` |
| `selections/plot_2_cells_as_coordinates` | `selections/plot_0_selectors_and_keys` | plain artists on `transform`: `Rectangle`, `Line2D`, `Ellipse`, `ax.annotate`, `ConnectionPatch` |
| `selections/plot_3_set_properties` | `selections/plot_1_set` (kept file) | cell and text keys of `set`, `height`, `visible=False`, span texts, `t.titles` |
| `selections/plot_6_set_functions` | `selections/plot_1_set` | functions as property values, header and label values, None and NaN |
| `selections/plot_7_text_shortcuts` | `selections/plot_1_set` | `bold`, `italic`, `color` with value, mapping, function |
| `selections/plot_4_conditions` | `selections/plot_2_conditions_and_levels` (kept file) | masks, functions, `pd.col`, `where`, `per=` blocks |
| `selections/plot_5_levels_and_set_operations` | `selections/plot_2_conditions_and_levels` | level names, `\|`, `&`, `-`, `label_columns` |

## Headers 5 -> 3

| Old | New | Keeps |
|---|---|---|
| `headers/plot_0_header_presets` | `headers/plot_0_presets_and_options` (kept file) | `booktabs`, `plain_header`, `boxed`, `grouped` |
| `headers/plot_4_header_options` | `headers/plot_0_presets_and_options` | `HeaderStyle`, header height, `va`, edge width, `vertical_lines`, `span="blank"` |
| `headers/plot_1_period_columns` | `headers/plot_1_column_types` | `Period` columns, `breaks_frequency`, `dataclasses.replace` on a preset |
| `headers/plot_2_column_types` | `headers/plot_1_column_types` (kept file) | `HeaderLayout`, `expand_datetimes`, `expand_intervals`, `expand_split` |
| `headers/plot_3_coloured_groups` | `headers/plot_2_coloured_groups` | unchanged apart from the number |

## Rows 5 -> 3

| Old | New | Keeps |
|---|---|---|
| `rows/plot_0_row_presets` | `rows/plot_0_row_styles` (kept file) | `indented_rows`, `title_rows`, `label_columns` |
| `rows/plot_zebra_stripes` | `rows/plot_0_row_styles` | `t.rows[::2].set(facecolor=)`, mask |
| `rows/plot_2_custom_row_style` | `rows/plot_0_row_styles` | `RowStyle`: indent, bold parents, shaded titles, half-height empty row |
| `rows/plot_1_row_layout` | `rows/plot_1_row_layout` | unchanged |
| `rows/plot_3_title_rows` | `rows/plot_2_title_rows` | unchanged apart from the number |

## Layers 16 -> 6

| Old | New | Keeps |
|---|---|---|
| `layers/plot_0_configurations` | `layers/plot_0_basics` (kept file) | `shade`, `span`, `outline`, `rule`, `annotate`, `add_note` |
| `layers/plot_4_selection_gaps` | `layers/plot_0_basics` | `per="cell"` across title rows |
| `layers/plot_1_heat` | `layers/plot_1_heat_and_highlights` (kept file) | `heat`, `colorbar=` (the `map_cells` figure goes to `plot_5_own_layers`) |
| `layers/plot_6_highlights` | `layers/plot_1_heat_and_highlights` | `highlight_max`, `_min`, `_between`, `_null`, `axis=` |
| `layers/plot_5_data_bars_icons` | `layers/plot_2_marks_in_cells` (kept file) | `data_bars`, `icons`, `delta_arrows` |
| `layers/plot_8_ratings_status` | `layers/plot_2_marks_in_cells` | `ratings`, `status` |
| `layers/plot_5_footnotes` | `layers/plot_3_footnotes_brackets_badges` (kept file) | `add_footnote`, numbering in reading order |
| `layers/plot_brackets_badges` | `layers/plot_3_footnotes_brackets_badges` | `add_bracket` (bracket and brace), `add_badge` |
| `layers/plot_7_images` | `layers/plot_4_images_and_content` (kept file) | `images`, `ImageLayer` |
| `layers/plot_9_content_layers` | `layers/plot_4_images_and_content` | `in_layout=True`, `Layer.set_in_layout` |
| `layers/plot_2_base_layers` | `layers/plot_5_own_layers` (kept file) | `TextLayer`, `AxesLayer`, `LinkLayer` |
| `layers/plot_3_own_layer` | `layers/plot_5_own_layers` | a `Polygon` on `selection.transform`, `map_cells` |
| (second figure of `layers/plot_1_heat`) | `layers/plot_5_own_layers` | heat rebuilt with `map_cells` and `PatchLayer` |
| `layers/plot_confusion_matrix` | `creative/plot_matrices` (kept file) | `heat`, `add_bracket` on both axes, diagonal `outline` |
| `layers/plot_correlation_circles` | `creative/plot_matrices` | `map_cells` with a `Circle` per cell |
| `layers/plot_life_calendar` | `creative/plot_calendars` | 52 x 80 grid, `iloc`, `shade`, `outline`, `annotate` |
| `layers/plot_weekly_timetable` | `creative/plot_calendars` | `span` over empty cells, label slice `t.loc[first:last, day]` |

## Charts in cells 4 -> 2

| Old | New | Keeps |
|---|---|---|
| `charts_in_cells/plot_0_sparklines` | `charts_in_cells/plot_0_sparklines_and_bars` (kept file) | `cell_sparkline`, shared and own scale |
| `charts_in_cells/plot_1_bars_shared_scale` | `charts_in_cells/plot_0_sparklines_and_bars` | `cell_bar`, `cell_range` |
| `charts_in_cells/plot_2_axes_over_span` | `charts_in_cells/plot_1_span_axes_and_winloss` (kept file) | `add_axes` over a span, `empty_cols` |
| `charts_in_cells/plot_3_winloss_and_bullet` | `charts_in_cells/plot_1_span_axes_and_winloss` | `cell_winloss`, `cell_bullet` |

## Alignment and chart links 8 -> 4

| Old | New | Keeps |
|---|---|---|
| `alignment/plot_0_table_below_time_series` | `alignment/plot_0_tables_aligned_to_charts` (kept file) | `align_below` with date edges |
| `alignment/plot_2_tables_under_monthly_bars` | `alignment/plot_0_tables_aligned_to_charts` | `align_below` without edges, `align_columns` to another table |
| `alignment/plot_1_labels_beside_bars` | `alignment/plot_0_tables_aligned_to_charts` | `align_beside` |
| `chart_links/plot_0_trend_across_rows` | `chart_links/plot_0_cell_centres` (kept file) | `add_row_axes`, `add_column_axes`, `add_color_key`, `empty_cols` |
| `chart_links/plot_2_chart_row` | `chart_links/plot_0_cell_centres` | empty `"_chart"` row holding a chart |
| `chart_links/plot_schedule` | `chart_links/plot_1_schedule` | unchanged apart from the number |
| `chart_links/plot_1_lines_to_a_chart` | `chart_links/plot_2_connections` (kept file) | `add_connection` to a chart, colour key |
| `chart_links/plot_rank_change` | `chart_links/plot_2_connections` | `add_connection` between two tables |

## Back ends and Styler 3 -> 2

| Old | New | Keeps |
|---|---|---|
| `integrations/plot_1_blume_layers` | `integrations/plot_0_back_ends` (kept file) | `backend="blume"` with layers |
| `integrations/plot_2_plottable_layers` | `integrations/plot_0_back_ends` | `Table.wrap` on plottable, `span` raises |
| `styler/plot_0_draw_styler` | `styler/plot_0_draw_styler` | unchanged |

## Showcases 18 -> 10

| Old | New | Keeps |
|---|---|---|
| `design/plot_0_financial_summary` | kept | `title_rows`, `fmt_number`, frame |
| `design/plot_3_project_status` | `design/plot_1_project_status` | `data_bars`, `status` |
| `design/plot_5_regression_results` | `design/plot_2_regression_results` | spanning header, standard errors |
| `design/plot_7_comparison_matrix` | `design/plot_3_comparison_matrix` | `ratings`, `outline` |
| `design/plot_1_survey_results` | removed | spanning header: in regression results; `add_footnote`: in layers |
| `design/plot_2_regional_statistics` | removed | indented rows and missing symbol: in rows and `tables/plot_1_formats` |
| `design/plot_4_ranking_changes` | removed | `delta_arrows`: in layers; stripes: in rows |
| `design/plot_6_kpi_table` | removed | signed `data_bars`, `where`: in layers and selections |
| `creative/plot_hand_drawn_review` | kept | `PathLayer`, `LayerGroup`, `OUTLINE_ZORDER`, sketch style |
| `creative/plot_marker_pen` | kept | own verb chained with built-in verbs, `add_connection` |
| `creative/plot_receipt` | kept | `FILL_ZORDER`, dashed `rule` |
| `creative/plot_ribbon_headers` | kept | `HeaderStyle`, `ImageLayer`, header shapes |
| `creative/plot_rain_calendar` | `creative/plot_calendars` (kept file) | `heat`, own `TextLayer` verb, `where` |
| `creative/plot_sticky_notes` | removed | own verb from `annotate` and `t.layers[label]`: in marker pen |
