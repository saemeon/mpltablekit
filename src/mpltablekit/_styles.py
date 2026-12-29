"""Draw a `HeaderStyle` and a `RowStyle` on a table.

Texts that fit one cell stay cell texts, so selections and the table's auto font
size reach them. Span texts, title texts, rules, boxes and lines are plain
matplotlib artists on a selection's ``transform``, so they follow the cells.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Patch, Rectangle
from matplotlib.text import Text
from matplotlib.transforms import (
    Affine2DBase,
    IdentityTransform,
    ScaledTranslation,
    Transform,
)

from . import _backend, _cellprops, _sizes, _table
from ._backend import HEADER_RULE_ZORDER
from ._celltext import CellText
from ._select.headers import BreakRule, HeaderLayout, HeaderStyle, expand
from ._select.rows import RowLayout, RowStyle, _paths
from ._select.spec import Region, TableSpec

#: Indent per level without a row style, in em: the step of `indented_rows`.
DEFAULT_INDENT = 1.0

#: Look of a title row inserted in a table without a row style: as `title_rows`.
DEFAULT_TITLE_PROPS = {"fontweight": "bold"}

#: Gap at each end of a trimmed span rule, in em (booktabs' ``cmidrulekern``).
TRIM_EM = 0.5


@dataclass
class Parts:
    """What `prepare` worked out for `draw`.

    Attributes
    ----------
    body : pandas.DataFrame
        Data drawn in the body, without its empty rows.
    spec : TableSpec
        Structure of the drawn table.
    texts : list of list of str
        Text of each drawn cell.
    header : HeaderLayout
        Header levels and spans.
    rows : RowLayout
        Row labels, as drawn.
    header_style : HeaderStyle or None
        Style of the header; None for plain cells.
    row_style : RowStyle or None
        Style of the row labels; None for plain cells.
    paths : list of tuple
        Labels of each body row, down to its own, for the "columns" mode.
    layout : RowLayout
        Row layout before the styles change it (`rows` has no titles in the
        "columns" mode and holds the space below the header): what the row
        verbs change.
    inserted_titles : sequence of bool
        For each entry of ``rows.title_rows``, whether `insert_title_row` made
        it. Such a title is drawn over its row also without a row style.
    draw_levels : bool
        If True, the indent steps are drawn also without a row style (after
        `indent`).
    """

    body: pd.DataFrame
    spec: TableSpec
    texts: list[list[str]]
    header: HeaderLayout
    rows: RowLayout
    header_style: HeaderStyle | None
    row_style: RowStyle | None
    paths: list[tuple[Any, ...]]
    layout: RowLayout
    inserted_titles: Sequence[bool] = ()
    draw_levels: bool = False


def prepare(
    data: pd.DataFrame,
    header: HeaderStyle | None = None,
    header_layout: HeaderLayout | None = None,
    rows: RowStyle | None = None,
    *,
    empty_cols: Sequence[int] = (),
    breaks: BreakRule | Sequence[BreakRule] | None = None,
    row_layout: RowLayout | None = None,
    inserted_titles: Sequence[bool] = (),
    draw_levels: bool = False,
) -> Parts:
    """Return the spec and the cell texts of a table with styles.

    `row_layout`, if given, replaces the layout read from the index of `data`:
    the layout after `indent`, `insert_title_row` or `insert_empty_row`.
    """
    if row_layout is None:
        row_layout = RowLayout.from_frame(data)
    layout = row_layout
    if not inserted_titles:
        inserted_titles = [False] * len(layout.title_rows)
    body = row_layout.data
    if header_layout is None:
        expander = None if header is None else expand.auto
        header_layout = HeaderLayout.from_columns(
            body.columns, expand=expander, breaks=breaks
        )
    paths = _row_paths(body.index)
    label_cols = 1
    if rows is not None and rows.mode == "columns":
        label_cols = max(len(p) for p in paths) if paths else 1
        row_layout = dataclasses.replace(row_layout, title_rows=[])
    if header is not None and header.space_below:
        empty = [0] * header.space_below + list(row_layout.empty_rows)
        entries = row_layout.empty_entries
        if entries is not None:
            entries = [entry + header.space_below for entry in entries]
        row_layout = dataclasses.replace(
            row_layout, empty_rows=empty, empty_entries=entries
        )
    spec = TableSpec.from_frame(
        body,
        header=header_layout,
        rows=row_layout,
        label_cols=label_cols,
        empty_cols=empty_cols,
    )
    parts = Parts(
        body, spec, [], header_layout, row_layout, header, rows, paths,
        layout, tuple(inserted_titles), draw_levels,
    )  # fmt: skip
    if header is None and rows is None:
        parts.texts = _table._texts(
            spec, body, header_layout, row_layout, _title_flags(parts)
        )
    else:
        parts.texts = _texts(parts)
    return parts


def draw(t: _table.Table, parts: Parts) -> list[Artist]:
    """Draw the styles of `parts` on a table; return the artists added."""
    artists = []
    if parts.header_style is not None:
        artists += _draw_header(t, parts.header, parts.header_style)
    if parts.row_style is not None:
        artists += _draw_rows(t, parts)
    else:
        artists += _draw_plain_rows(t, parts)
    return artists


# --------------------------------------------------------------------------------------
# texts


def _row_paths(index: pd.Index) -> list[tuple[Any, ...]]:
    if isinstance(index, pd.MultiIndex):
        return _paths(index)
    return [(label,) for label in index]


def _texts(parts: Parts) -> list[list[str]]:
    spec, header, style = parts.spec, parts.header, parts.header_style
    if style is not None and style.span == "blank":
        header_texts = header.blanked()
    else:
        header_texts = [list(level) for level in header.texts]
        if style is not None:
            for span in header.spans:
                if span.width > 1:
                    for col in range(span.start_col, span.end_col + 1):
                        header_texts[span.level][col] = ""
    labels = _label_texts(parts)
    # without a row style, a title is the text of its first label cell, as in
    # `table`, unless a verb inserted it: that one is drawn over its row
    titles = iter(_drawn_titles(parts))
    inserted = iter(_title_flags(parts))
    texts = []
    for row_track in spec.drawn_rows:
        title = ""
        if row_track.region is Region.TITLE and parts.row_style is None:
            title = "" if next(inserted) else next(titles)
        line = []
        for col_track in spec.drawn_cols:
            row, col = row_track.region, col_track.region
            text = ""
            if row is Region.HEADER and col is Region.BODY:
                text = header_texts[row_track.pos][col_track.pos]
            elif row is Region.TITLE and col is Region.LABEL and col_track.pos == 0:
                text = title
            elif row is Region.BODY and col is Region.LABEL:
                text = labels[row_track.pos][col_track.pos]
            elif row is Region.BODY and col is Region.BODY:
                value = parts.body.iat[row_track.pos, col_track.pos]
                text = "" if _table._is_missing(value) else str(value)
            line.append(text)
        texts.append(line)
    return texts


def _drawn_titles(parts: Parts) -> list[str]:
    """Return the title texts, from the top."""
    return [text for _, text in sorted(parts.rows.title_rows, key=lambda t: t[0])]


def _title_flags(parts: Parts) -> list[bool]:
    """Return whether a verb inserted each title row, from the top."""
    if not parts.rows.title_rows:
        return []
    given = zip(parts.rows.title_rows, parts.inserted_titles, strict=True)
    # sorted() is stable, as in TableSpec.drawn_rows
    return [flag for _, flag in sorted(given, key=lambda pair: pair[0][0])]


def _label_texts(parts: Parts) -> list[list[str]]:
    n_cols = parts.spec.n_label_cols
    style = parts.row_style
    if style is None or style.mode != "columns":
        return [[label] + [""] * (n_cols - 1) for label in parts.rows.labels]
    texts = [[""] * n_cols for _ in parts.paths]
    over_rows = {(level, first) for level, first, _, _ in _groups(parts)}
    # an outer label stands once, in the first row of its run, as in a pivot table
    for level, first, _last, label in _runs(parts):
        texts[first][level] = "" if (level, first) in over_rows else label
    return texts


def _groups(parts: Parts) -> list[tuple[int, int, int, str]]:
    """Return the runs whose label stands over their rows (`RowStyle.group_props`)."""
    style = parts.row_style
    if style is None or style.mode != "columns" or style.group_props is None:
        return []
    groups = [
        run
        for run in _runs(parts)
        # a row that ends at this level has no rows below it to stand beside
        if any(len(path) > run[0] + 1 for path in parts.paths[run[1] : run[2] + 1])
    ]
    return groups


def _runs(parts: Parts) -> list[tuple[int, int, int, str]]:
    """Return the label runs of the "columns" mode: (level, first row, last row, text).

    On each level, adjacent rows with the same labels down to that level form one
    run; an empty row between them breaks it.
    """
    paths, breaks = parts.paths, set(parts.rows.empty_rows)
    runs = []
    for level in range(parts.spec.n_label_cols):
        start = None
        for r in range(len(paths) + 1):
            same = (
                start is not None
                and r < len(paths)
                and r not in breaks
                and len(paths[r]) > level
                and paths[r][: level + 1] == paths[start][: level + 1]
            )
            if same:
                continue
            if start is not None:
                runs.append((level, start, r - 1, str(paths[start][level])))
            start = r if r < len(paths) and len(paths[r]) > level else None
    return runs


# --------------------------------------------------------------------------------------
# header


def _draw_header(
    t: _table.Table, layout: HeaderLayout, style: HeaderStyle
) -> list[Artist]:
    spec, ax = t.spec, _backend.get_axes(t.artist)
    n_levels, (n_rows, n_cols) = spec.n_header, spec.shape
    artists: list[Artist] = []
    if n_levels == 0:
        return artists
    ref = t.backend.cell(n_levels - 1, n_cols - 1)

    for span in layout.spans:
        first, last = spec.drawn_col(span.start_col), spec.drawn_col(span.end_col)
        sel = t.cells[span.level, first : last + 1]
        text = None
        if style.span == "spancell" and span.width > 1:
            text = _span_text(t, span.label, sel)
            artists.append(text)
        if span.label and span.width > 1:
            _sizes.of(t).spans.append((span.level, first, last, text))
        if style.box_spans:
            box = Rectangle(
                (0, 0), 1, 1, transform=sel.transform, fill=False,
                linewidth=style.rule_width, zorder=HEADER_RULE_ZORDER, clip_on=False,
                gid="mtk-header-box",
            )  # fmt: skip
            artists.append(ax.add_patch(box))
        if style.span_rules and span.width > 1 and span.level < n_levels - 1:
            artists.append(
                _span_rule(
                    ax, sel.transform, style, ref.get_fontsize(), "mtk-span-rule"
                )
            )

    full = slice(None)
    rules = [
        (style.top_rule, t.cells[0, full], 1, "mtk-top-rule"),
        (style.header_rule, t.cells[n_levels - 1, full], 0, "mtk-header-rule"),
        (style.bottom_rule, t.cells[n_rows - 1, full], 0, "mtk-bottom-rule"),
    ]
    for wanted, sel, y, gid in rules:
        if wanted:
            artists.append(_hline(ax, sel.transform, y, style.rule_width, gid))

    for row0, row1, col in _vertical_lines(spec, layout, style):
        sel = t.cells[row0:row1, col]
        line = Line2D(
            [0, 0], [0, 1], transform=sel.transform, color="k",
            linewidth=style.rule_width, zorder=HEADER_RULE_ZORDER, clip_on=False,
            gid="mtk-header-vline",
        )  # fmt: skip
        artists.append(ax.add_line(line))

    # cell settings after the span texts exist, so that they reach them too
    t.cells[0:n_levels, :].set(visible_edges="")
    if style.pad is not None:
        t.cells[0:n_levels, :].set(pad=style.pad)
    for row in range(n_levels):
        level = t.cells[row, :]
        level.set(ha=style.align_of(row))
        if row in style.bold_levels:
            level.set(fontweight="bold")
    return artists


def _vertical_lines(
    spec: TableSpec, layout: HeaderLayout, style: HeaderStyle
) -> list[tuple[int, int, int]]:
    """Return (first row, row after the last, drawn column) of each line at a left.

    Lines in one column that touch join into one, so no line is drawn twice.
    """
    if style.vertical_lines == "none":
        return []
    n_levels = layout.nlevels
    levels = [0] if style.vertical_lines == "groups" else range(n_levels)
    rows: dict[int, set[int]] = {}
    for span in layout.spans:
        col = spec.drawn_col(span.start_col)
        if span.level not in levels or col == 0:
            continue
        if style.vertical_lines == "labels":
            if span.label:
                rows.setdefault(col, set()).add(span.level)
        else:
            rows.setdefault(col, set()).update(range(span.level, n_levels))
    lines = []
    for col, covered in sorted(rows.items()):
        ordered = sorted(covered)
        start = ordered[0]
        for prev, row in zip(ordered, [*ordered[1:], None], strict=True):
            if row != prev + 1:
                lines.append((start, prev + 1, col))
                start = row
    return lines


def _hline(ax: Axes, transform: Transform, y: float, width: float, gid: str) -> Line2D:
    line = Line2D(
        [0, 1], [y, y], transform=transform, color="k", linewidth=width,
        solid_capstyle="butt", zorder=HEADER_RULE_ZORDER, clip_on=False, gid=gid,
    )  # fmt: skip
    return ax.add_line(line)


def _span_rule(
    ax: Axes, transform: Transform, style: HeaderStyle, fontsize: float, gid: str
) -> Artist:
    if not style.trim_span_rules:
        return _hline(ax, transform, 0, style.rule_width, gid)
    trim = TRIM_EM * fontsize / 72  # inches
    dpi = _backend.get_figure(ax).dpi_scale_trans
    rule = ConnectionPatch(
        (0, 0), (1, 0),
        coordsA=transform + ScaledTranslation(trim, 0, dpi),
        coordsB=transform + ScaledTranslation(-trim, 0, dpi),
        arrowstyle="-", shrinkA=0, shrinkB=0, linewidth=style.rule_width,
        capstyle="butt", zorder=HEADER_RULE_ZORDER, clip_on=False, gid=gid,
    )  # fmt: skip
    ax.add_artist(rule)
    return rule


def _span_text(t: _table.Table, label: str, sel, gid: str = "mtk-span-text") -> Text:
    """Draw a text over the cells of a selection, as the text of each of them.

    It starts centred with the look of the first cell's text; `Selection.set` on
    any covered cell changes it (`_cellprops.SpanText`).
    """
    first = t.backend.cell(sel.rows[0], sel.cols[0])
    cell_text = first.get_text()
    text = _LabelText(
        0.5, 0.5, label, horizontalalignment="center", verticalalignment="center",
        fontproperties=cell_text.get_fontproperties(), color=cell_text.get_color(),
        clip_on=False, gid=gid,
        # it stands for the cell texts, so a `span` covers it as it covers those
        zorder=_backend.CONTENT_ZORDER,
    )  # fmt: skip
    _backend.get_axes(t.artist).add_artist(text)
    _cellprops.SpanText(t, text, sel)
    return text


# --------------------------------------------------------------------------------------
# rows


class _LabelText(CellText):
    """A label over several cells; not drawn where a `span` covers all of them."""

    covers: tuple[Patch, ...] = ()

    def draw(self, renderer: Any) -> None:
        if not _backend.is_covered(self.covers):
            super().draw(renderer)


class EmOffset(Affine2DBase):
    """Shift a text to the right by a length in em of its own font size.

    The shift is read at each draw, so it follows the font size and the dpi.
    """

    def __init__(self, text: Text, em: float) -> None:
        super().__init__()
        self._text = text
        self.em = em

    def get_matrix(self) -> np.ndarray:
        fig = self._text.get_figure(root=True)
        dpi = 72.0 if fig is None else fig.dpi
        # Text.get_fontsize returns points; the stub also allows a str
        dx = self.em * self._text.get_fontsize() / 72 * dpi  # ty: ignore[unsupported-operator]
        matrix = np.array([[1.0, 0.0, dx], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        return matrix


def _draw_rows(t: _table.Table, parts: Parts) -> list[Artist]:
    spec, style, layout = parts.spec, parts.row_style, parts.rows
    assert style is not None
    artists: list[Artist] = []
    _, text_props, _ = _cellprops.split(style.title_props)
    _sizes.of(t).indent = style.indent
    for r in range(len(parts.body)):
        row = spec.drawn_row(r)
        if spec.n_label_cols:
            t.cells[row, 0 : spec.n_label_cols].set(ha="left")
        if style.mode == "columns":
            continue
        label = t.cells[row, 0]
        apply_indent(t, parts, r)
        if style.parent_bold and layout.parents[r]:
            label.set(fontweight="bold")
        if style.mode == "titles" and len(parts.paths[r]) == 1 and layout.parents[r]:
            # a first-level row of its own gets the title look of its text only
            label.set(**text_props)

    for level, first, last, label in _groups(parts):
        sel = t.cells[spec.drawn_row(first) : spec.drawn_row(last) + 1, level]
        artists.append(_span_text(t, label, sel, gid="mtk-group-text"))
        _open_inner_edges(t, sel)
        props = style.group_props or {}
        # a level label lines up with the labels that have no group
        sel.set(**{"ha": "center" if props.get("rotation") else "left", **props})

    titles = zip(
        spec.title_rows(), _drawn_titles(parts), _title_flags(parts), strict=True
    )
    for row, label, inserted in titles:
        sel = t.cells[row, :]
        artists.append(_span_text(t, label, sel, gid="mtk-title-text"))
        props = dict(style.title_props)
        # an inserted title reads as a title in every row style, unless the
        # style sets its weight (owner, 2026-12-19)
        if inserted:
            props.setdefault("fontweight", "bold")
        sel.set(ha="left", **props)

    if style.empty_row_height != 1.0:
        for row in spec.empty_rows():
            t.cells[row, :].set(height=style.empty_row_height)

    if style.label_space:
        _widen_labels(t, style.label_space)
    return artists


def _open_inner_edges(t: _table.Table, sel: Any) -> None:
    """Hide the edges between the cells of a column, which cross a text over them."""
    rows = sel.rows
    for row in rows:
        cell = t.backend.cell(row, sel.cols[0])
        edges = getattr(cell, "visible_edges", "")
        edges = {
            "closed": "BRTL",
            "open": "",
            "horizontal": "BT",
            "vertical": "RL",
        }.get(edges, edges)
        hidden = ("T" if row != rows[0] else "") + ("B" if row != rows[-1] else "")
        kept = "".join(edge for edge in edges if edge not in hidden)
        if kept != edges:
            t.cells[row, sel.cols[0]].set(visible_edges=kept)


def _draw_plain_rows(t: _table.Table, parts: Parts) -> list[Artist]:
    """Draw what the row verbs gave a table without a row style."""
    spec = parts.spec
    artists: list[Artist] = []
    flags, titles = _title_flags(parts), _drawn_titles(parts)
    for row, label, inserted in zip(spec.title_rows(), titles, flags, strict=True):
        if inserted:
            sel = t.cells[row, :]
            artists.append(_span_text(t, label, sel, gid="mtk-title-text"))
            sel.set(ha="left", **DEFAULT_TITLE_PROPS)
    if parts.draw_levels:
        draw_levels(t, parts)
    return artists


def draw_levels(t: _table.Table, parts: Parts) -> None:
    """Draw the indent steps of a table without a row style, as `indented_rows`."""
    spec = parts.spec
    _sizes.of(t).indent = DEFAULT_INDENT
    for r in range(len(parts.body)):
        t.cells[spec.drawn_row(r), 0 : spec.n_label_cols].set(ha="left")
        apply_indent(t, parts, r)


def apply_indent(t: _table.Table, parts: Parts, r: int) -> None:
    """Shift the label text of a body row by its indent steps."""
    style = parts.row_style
    step = DEFAULT_INDENT if style is None else style.indent
    text = t.backend.cell(parts.spec.drawn_row(r), 0).get_text()
    em = _level(parts, r) * step
    if em:
        text.set_transform(EmOffset(text, em))
    elif isinstance(text.get_transform(), EmOffset):
        # a cell places its text in display coordinates: no indent is the identity
        text.set_transform(IdentityTransform())
    t.artist.stale = True


def _level(parts: Parts, r: int) -> int:
    """Return the indent steps of a body row under the row style."""
    level = parts.rows.levels[r]
    path = parts.paths[r]
    style = parts.row_style
    if (
        style is not None
        and style.mode == "titles"
        and level
        and (path[0],) in parts.paths
    ):
        level -= 1
    return level


def _widen_labels(t: _table.Table, em: float) -> None:
    """Add `em` to the width of the last label column, at each draw."""
    if t.spec.n_label_cols:
        _sizes.of(t).label_space = em


__all__: Sequence[str] = []
