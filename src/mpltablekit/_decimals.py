"""Decimal alignment: texts of a column shifted so that their decimal marks line up.

A group of right-aligned texts ends at the padding of the cell; each text moves
left by what the longest tail (the text after the units digit) is longer than its
own. The tails are measured at each layout, before the column widths.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from matplotlib.text import Text
from matplotlib.transforms import IdentityTransform

from . import _sizes
from ._backend import get_figure
from ._styles import EmOffset

if TYPE_CHECKING:
    from .grid import Selection

# digits with thousands separators: comma, point, apostrophes, fixed spaces
_INTEGER = re.compile(r"\d(?:[\d.,'\u2019\u00a0\u2009\u200a\u202f]*\d)?")


def split_at(text: str, decimal: str) -> int | None:
    """Return the position after the units digit of the first number in a text.

    The first decimal mark followed by a digit, else the end of the first
    number, else the end of the text. None for a text that has no such place:
    an empty one, several lines, or a mark inside mathtext.
    """
    if not text.strip() or "\n" in text:
        return None
    mark = re.search(re.escape(decimal) + r"(?=\d)", text)
    if mark is not None:
        at = mark.start()
    else:
        number = _INTEGER.search(text)
        at = len(text) if number is None else number.end()
    if (text[:at].count("$") - text[:at].count(r"\$")) % 2:
        return None
    return at


class Group:
    """Texts of one column whose decimal marks line up."""

    def __init__(self, texts: list[Text], decimal: str) -> None:
        self.decimal = decimal
        self._offsets = [(text, EmOffset(text, 0.0)) for text in texts]
        for text, offset in self._offsets:
            text.set_transform(offset)

    def update(self, renderer: Any) -> None:
        """Measure the tails and set the shift of each text, in em of its font."""
        tails: list[tuple[EmOffset, float, float]] = []
        for text, offset in self._offsets:
            offset.em = 0.0
            # another alignment, set later, ends the decimal alignment of a text
            if text.get_horizontalalignment() != "right":
                continue
            at = split_at(text.get_text(), self.decimal)
            if at is None:
                continue
            em = renderer.points_to_pixels(text.get_fontsize())
            tails.append((offset, _width(text, at, renderer), em))
        longest = max((tail for _, tail, _ in tails), default=0.0)
        for offset, tail, em in tails:
            offset.em = (tail - longest) / em

    def discard(self, text: Text) -> None:
        """Take a text out of the group."""
        kept = []
        for member, offset in self._offsets:
            if member is not text:
                kept.append((member, offset))
            elif text.get_transform() is offset:
                text.set_transform(IdentityTransform())
        self._offsets = kept


def _width(text: Text, at: int, renderer: Any) -> float:
    """Return the drawn width of a text from a position on, in display units."""
    tail = text.get_text()[at:]
    if not tail:
        return 0.0
    part = Text()
    part.update_from(text)
    # the figure of a drawn text; the stub allows none
    part.set_figure(get_figure(text))
    part.set_text(tail)
    return part.get_window_extent(renderer).width


def align(sel: Selection, decimal: str) -> None:
    """Right-align the texts of a selection on their decimal marks, by column."""
    table = sel.get_table()
    groups = _sizes.of(table).decimals
    columns: dict[int, list[Text]] = {}
    for row, col in sel.positions:
        # a text over several cells is no text of the column
        if (row, col) not in table._span_texts:
            text = table.backend.cell(row, col).get_text()
            for group in groups:
                group.discard(text)
            columns.setdefault(col, []).append(text)
    groups.extend(Group(texts, decimal) for texts in columns.values())
    table.artist.stale = True


__all__: Sequence[str] = []
