"""Row structure of a drawn table: what `indent` and the insert verbs do.

`indent` changes the levels of the table's row layout and shifts the label
texts; the grid stays. An insert verb adds a title row or an empty row to the
layout and draws the grid again from the arguments of `table`.
"""

from __future__ import annotations

import dataclasses
import numbers
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import pandas as pd

from . import _styles
from ._select.keys import _is_label
from ._select.rows import RowLayout
from ._select.spec import Region, TableSpec, Track

if TYPE_CHECKING:
    from ._styles import Parts
    from ._table import Table
    from .grid import Selection


def _parts(t: Table, verb: str) -> Parts:
    """Return what the table was drawn from; raise if the verb cannot change it."""
    parts = t._parts
    if parts is None:
        msg = f"{verb} needs a table made by mtk.table, not a wrapped table"
        raise NotImplementedError(msg)
    if parts.row_style is not None and parts.row_style.mode == "columns":
        msg = (
            f"{verb} does not work with the label_columns row style, which draws "
            "one label column per level and no title rows; use indented_rows or "
            "title_rows"
        )
        raise ValueError(msg)
    return parts


def indent(t: Table, selection: Selection, steps: int) -> None:
    """Change the indent level of the data rows of a selection by `steps`."""
    parts = _parts(t, "indent")
    if isinstance(steps, bool) or not isinstance(steps, numbers.Integral):
        raise TypeError(f"indent steps {steps!r}: a whole number")
    tracks = [t.spec.drawn_rows[row] for row in selection.rows]
    rows = sorted({track.pos for track in tracks if track.region == Region.BODY})
    if not rows:
        if selection.positions:
            msg = (
                "indent: the selection holds no cell of a data row; select label "
                "or body cells, e.g. t.rows[...]"
            )
            raise ValueError(msg)
        return
    layout = parts.layout
    levels = list(layout.levels)
    for r in rows:
        levels[r] = max(levels[r] + int(steps), 0)
    # a row is a parent if the next row has a larger level; this holds for the
    # changed rows and the row above each, the others keep what the index gave
    parents = list(layout.parents)
    for r in sorted({*rows, *(r - 1 for r in rows if r > 0)}):
        parents[r] = r + 1 < len(levels) and levels[r + 1] > levels[r]
    flipped = [r for r, parent in enumerate(parents) if parent != layout.parents[r]]
    parts.layout = dataclasses.replace(layout, levels=levels, parents=parents)
    parts.rows = dataclasses.replace(parts.rows, levels=levels, parents=parents)
    # the spec keeps its identity, so selections stay valid; its row layout
    # shows the new levels
    object.__setattr__(t.spec, "rows", parts.rows)
    style = parts.row_style
    with t._unstyled():
        if style is None and not parts.draw_levels:
            parts.draw_levels = True
            _styles.draw_levels(t, parts)
        for r in rows:
            _styles.apply_indent(t, parts, r)
        if style is not None and style.parent_bold:
            for r in flipped:
                weight = "bold" if parents[r] else "normal"
                t.cells[t.spec.drawn_row(r), 0].set(fontweight=weight)


def insert_row(
    t: Table, selection: Selection, verb: str, where: str, **row: Any
) -> Selection:
    """Insert a title row (``text=``) or an empty row (``height=``); return it.

    An empty row may get a ``key=``, which `t.rows` and `t.loc` reach.
    """
    parts = _parts(t, verb)
    t._use(selection)
    if where not in ("above", "below"):
        raise ValueError(f"where {where!r}: use 'above' or 'below'")
    if "height" in row:
        height = row["height"]
        if isinstance(height, bool) or not isinstance(height, numbers.Real):
            raise TypeError(f"height {height!r}: a multiple of a body row height")
        if height <= 0:
            raise ValueError(f"height {height!r}: a number above 0")
    if t._in_theme:
        raise RuntimeError(f"{verb}: the style function of a theme inserts no rows")
    if t._styled is not None:
        msg = (
            f"insert rows before you style the table: {t._styled} came before "
            f"{verb}, which draws the grid again; call {verb} right after "
            "mtk.table(), before set, bold, layers and add_* verbs"
        )
        raise RuntimeError(msg)
    if getattr(t, "_alignment", None) is not None:
        msg = (
            f"insert rows before you align the table: {verb} draws the grid "
            "again; call it before align_below, align_beside, align_columns "
            "and align_rows"
        )
        raise RuntimeError(msg)
    if not selection.positions:
        raise ValueError(f"{verb}: the selection holds no cell")
    spec = t.spec
    drawn = selection.rows[0] if where == "above" else selection.rows[-1]
    track = spec.drawn_rows[drawn]
    allowed = (Region.BODY, Region.TITLE) if where == "above" else (Region.BODY,)
    if track.region not in allowed:
        side = "first" if where == "above" else "last"
        msg = (
            f"{verb}: the {side} selected row is a {track.region.value} row; "
            f"select a data row{' or a title row' if where == 'above' else ''}"
        )
        raise ValueError(msg)
    pos = track.pos if where == "above" else track.pos + 1
    if "text" in row and pos == len(spec.index):
        msg = (
            f"{verb}: no data row stands below the last row, and a title row "
            "stands above a data row; use where='above'"
        )
        raise ValueError(msg)

    layout = parts.layout
    titles, flags = list(layout.title_rows), list(parts.inserted_titles)
    empty = list(layout.empty_rows)
    heights = list(t._empty_heights)
    keys, entries = _empty_keys(layout)
    if "text" in row:
        if track.region == Region.TITLE:
            # before the selected title, which stands above the same data row
            at = _title_entry(spec, titles, drawn)
        else:
            at = len(titles) if where == "above" else 0
        titles.insert(at, (pos, str(row["text"])))
        flags.insert(at, True)
    else:
        # the inserted rows come first, so `t._empty_heights` holds one height
        # per entry from the first; the keys of the index follow their entries
        at = len(heights)
        empty.insert(at, pos)
        heights.append(float(row["height"]))
        entries = [entry + (entry >= at) for entry in entries]
        if row.get("key") is not None:
            keys = _add_key(keys, row["key"], spec.index)
            entries.append(at)
    new = dataclasses.replace(
        layout,
        title_rows=titles,
        empty_rows=empty,
        empty_index=keys,
        empty_entries=entries,
    )
    _redraw(t, new, flags, heights)
    t._last_insert = verb

    drawn_layout = t._parts.rows if t._parts is not None else new
    if "text" in row:
        new_row = _drawn(
            t.spec, Region.TITLE, [p for p, _ in drawn_layout.title_rows], at
        )
    else:
        new_row = _inserted_empty_rows(t.spec, drawn_layout, new)[at]
    return t.cells[new_row, :]


def _empty_keys(layout: RowLayout) -> tuple[pd.Index, list[int]]:
    """Return the keys of the empty rows of a layout and the entry of each."""
    keys = layout.empty_index
    if keys is None:
        keys = pd.Index([])
    entries = layout.empty_entries
    if entries is None:
        # the keys of the index belong to the last entries (`TableSpec`)
        n = len(layout.empty_rows)
        entries = range(n - len(keys), n)
    return keys, list(entries)


def _add_key(keys: pd.Index, key: Any, index: pd.Index) -> pd.Index:
    """Return `keys` with the key of a new empty row; raise if it is taken."""
    if not _is_label(key):
        msg = f"key {key!r}: a label, as in the row index (str, number or tuple)"
        raise TypeError(msg)
    for taken, what in ((index, "a data row"), (keys, "an empty row")):
        # in a MultiIndex, a key of the first levels reaches every row under it
        if key in taken:
            msg = (
                f"key {key!r} already reaches {what}; give the empty row a key "
                'of its own, e.g. "_chart"'
            )
            raise ValueError(msg)
    if not len(keys) and isinstance(index, pd.MultiIndex):
        keys = index[[]]
    try:
        added = keys.insert(len(keys), key)
    except ValueError as error:
        msg = (
            f"key {key!r}: a label of the first level, or a tuple of one label "
            f"per level of the row MultiIndex ({index.nlevels})"
        )
        raise ValueError(msg) from error
    return added


def _title_entry(spec: TableSpec, titles: Sequence[tuple[int, str]], row: int) -> int:
    """Return the entry of `titles` that a drawn title row shows."""
    k = spec.title_rows().index(row)
    # sorted() is stable, as in TableSpec.drawn_rows
    order = sorted(range(len(titles)), key=lambda i: titles[i][0])
    return order[k]


def _drawn(spec: TableSpec, region: Region, given: Sequence[int], entry: int) -> int:
    """Return the drawn row of one entry of the inserted rows of a region.

    `given` holds the data position of each entry; entries of one position are
    drawn in their order.
    """
    pos = given[entry]
    nth = list(given[:entry]).count(pos)
    track = Track(region, pos)
    found = [i for i, each in enumerate(spec.drawn_rows) if each == track]
    return found[nth]


def _inserted_empty_rows(
    spec: TableSpec, drawn: RowLayout, layout: RowLayout
) -> dict[int, int]:
    """Return the drawn row of each entry of ``layout.empty_rows``.

    `drawn` is the layout as drawn: the header style may add empty rows before
    those of `layout`.
    """
    given = list(drawn.empty_rows)
    first = len(given) - len(layout.empty_rows)
    rows = {
        entry: _drawn(spec, Region.EMPTY, given, first + entry)
        for entry in range(len(layout.empty_rows))
    }
    return rows


def _redraw(
    t: Table, layout: RowLayout, flags: Sequence[bool], heights: Sequence[float]
) -> None:
    """Draw the grid of a table again, from a changed row layout."""
    # _table imports this module's caller; import here as _styles does
    from . import _sizes, _table
    from .layers import _live

    parts, build = t._parts, t._build
    assert parts is not None and build is not None
    _table._draw(
        build,
        t,
        row_layout=layout,
        inserted_titles=flags,
        draw_levels=parts.draw_levels,
    )
    t._empty_heights = list(heights)
    new = t._parts
    assert new is not None
    sizes = _sizes.of(t)
    drawn = _inserted_empty_rows(t.spec, new.rows, layout)
    for entry, height in enumerate(heights):
        sizes.rows[drawn[entry]] = height
    # what lies outside the grid follows the new one: the frame texts and the
    # group of the table's layers
    whole = t.cells[:, :]
    for entry in _live(t):
        entry.layer.selection = whole
    if t._layers is not None:
        t._layers.selection = whole
    t.artist.stale = True


__all__: Sequence[str] = []
