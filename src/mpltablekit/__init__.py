# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from ._backend import (
    CONTENT_ZORDER,
    FILL_ZORDER,
    HEADER_RULE_ZORDER,
    OUTLINE_ZORDER,
    SPAN_ZORDER,
    TABLE_ZORDER,
    TEXT_ZORDER,
)
from ._select.cells import Cells
from ._select.gridlike import GridLike
from ._select.headers import (
    HeaderLayout,
    HeaderSpan,
    HeaderStyle,
    booktabs,
    boxed,
    breaks,
    expand,
    grouped,
)
from ._select.headers import plain as plain_header
from ._select.periods import parse as parse_period
from ._select.rows import RowLayout, RowStyle
from ._select.rows import columns as label_columns
from ._select.rows import indent as indented_rows
from ._select.rows import titles as title_rows
from ._select.spec import Region, TableSpec, Track
from ._table import Table, table
from ._themes import Theme, minimal_theme, register_theme, report_theme, striped_theme
from ._version import __version__ as __version__
from .align import align_below, align_beside, align_columns, align_rows
from .brackets import add_badge, add_bracket
from .cellaxes import (
    add_axes,
    cell_bar,
    cell_bullet,
    cell_donut,
    cell_dot,
    cell_dumbbell,
    cell_hist,
    cell_interval,
    cell_range,
    cell_sparkline,
    cell_winloss,
    plot_column,
)
from .cellmarks import data_bars, delta_arrows, icons, images, two_line
from .cellsymbols import ratings, status
from .footnotes import add_footnote
from .formatters import fmt_number, fmt_percent
from .frame import Frame
from .grid import Selection
from .highlight import (
    highlight_between,
    highlight_max,
    highlight_min,
    highlight_null,
)
from .layers import (
    AxesLayer,
    CellContent,
    ImageLayer,
    Layer,
    LayerGroup,
    LinkLayer,
    PatchLayer,
    PathLayer,
    TextLayer,
    add_content,
    add_note,
    annotate,
    apply,
    heat,
    map_cells,
    outline,
    refuse_per,
    rule,
    selection_transform,
    shade,
    span,
)
from .links import add_color_key, add_column_axes, add_connection, add_row_axes
from .structure import indent, insert_empty_row, insert_title_row
from .textstyle import align_decimals, bold, color, italic

# Flat names for the namespaced helpers (owner, 2026-12-18: flat interface).
expand_periods = expand.periods
expand_datetimes = expand.datetimes
expand_intervals = expand.intervals
expand_split = expand.split
expand_auto = expand.auto
breaks_empty_labels = breaks.empty_labels
breaks_frequency = breaks.frequency

__all__ = [
    "CONTENT_ZORDER",
    "FILL_ZORDER",
    "Frame",
    "HEADER_RULE_ZORDER",
    "OUTLINE_ZORDER",
    "SPAN_ZORDER",
    "TABLE_ZORDER",
    "TEXT_ZORDER",
    "AxesLayer",
    "CellContent",
    "Cells",
    "GridLike",
    "HeaderLayout",
    "HeaderSpan",
    "HeaderStyle",
    "ImageLayer",
    "Layer",
    "LayerGroup",
    "LinkLayer",
    "PatchLayer",
    "PathLayer",
    "Region",
    "RowLayout",
    "RowStyle",
    "Selection",
    "Table",
    "TableSpec",
    "TextLayer",
    "Theme",
    "Track",
    "add_axes",
    "add_badge",
    "add_bracket",
    "add_color_key",
    "add_column_axes",
    "add_connection",
    "add_content",
    "add_footnote",
    "add_note",
    "add_row_axes",
    "align_below",
    "align_beside",
    "align_columns",
    "align_decimals",
    "align_rows",
    "annotate",
    "apply",
    "bold",
    "booktabs",
    "boxed",
    "breaks_empty_labels",
    "breaks_frequency",
    "cell_bar",
    "cell_bullet",
    "cell_donut",
    "cell_dot",
    "cell_dumbbell",
    "cell_hist",
    "cell_interval",
    "cell_range",
    "cell_sparkline",
    "cell_winloss",
    "color",
    "data_bars",
    "delta_arrows",
    "expand_auto",
    "expand_datetimes",
    "expand_intervals",
    "expand_periods",
    "expand_split",
    "fmt_number",
    "fmt_percent",
    "grouped",
    "heat",
    "highlight_between",
    "highlight_max",
    "highlight_min",
    "highlight_null",
    "icons",
    "images",
    "indent",
    "indented_rows",
    "insert_empty_row",
    "insert_title_row",
    "italic",
    "label_columns",
    "map_cells",
    "outline",
    "parse_period",
    "plain_header",
    "plot_column",
    "ratings",
    "refuse_per",
    "register_theme",
    "report_theme",
    "minimal_theme",
    "striped_theme",
    "rule",
    "selection_transform",
    "shade",
    "span",
    "status",
    "table",
    "title_rows",
    "two_line",
]
