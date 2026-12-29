"""Texts that wrap at the width of their cells instead of the figure's edge.

`CellText` is the text of a cell, or of a label over several cells. The layout
gives it the free width of its cells (``wrap_width``); the text breaks its lines
to that width each time it is measured or drawn. The string stays as given.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from matplotlib.text import Text
from matplotlib.transforms import Bbox

from ._backend import get_figure

ELLIPSIS = "\N{HORIZONTAL ELLIPSIS}"


class CellText(Text):
    """A text that wraps, and is cut, at the width of its cells."""

    #: Free width of the cells, in display units; None before the first layout.
    wrap_width: float | None = None
    _max_lines: int | None = None

    def get_max_lines(self) -> int | None:
        """Return the most lines the text takes; None without a limit."""
        return self._max_lines

    def set_max_lines(self, max_lines: int | None) -> None:
        """Set the most lines the text takes; a longer one ends in an ellipsis.

        Parameters
        ----------
        max_lines : int or None
            At least 1. If None, no limit.
        """
        whole = isinstance(max_lines, int) and not isinstance(max_lines, bool)
        if max_lines is not None and (not whole or max_lines < 1):
            raise ValueError(f"max_lines {max_lines!r}: a whole number from 1, or None")
        self._max_lines = max_lines
        self.stale = True

    def fits_cell(self) -> bool:
        """Return whether the text breaks or is cut at the width of its cells."""
        # the width of a rotated text is no limit to its lines
        return (self.get_wrap() or self._max_lines is not None) and not (
            self.get_rotation()
        )

    def least_width(self, renderer: Any) -> float:
        """Return the width a wrapped text needs at least: its longest word.

        In display units. A text with `max_lines` is cut, so it needs only the
        width of its ellipsis.
        """
        if self._max_lines is not None:
            return self._measure([ELLIPSIS], renderer)
        words = [w for line in self.get_text().split("\n") for w in _words(line)]
        return self._measure(words, renderer)

    def full_width(self, renderer: Any) -> float:
        """Return the width the text needs if it does not break, in display units."""
        return self._measure(self.get_text().split("\n"), renderer)

    def _measure(self, parts: Sequence[str], renderer: Any = None) -> float:
        """Return the largest drawn width of some strings, in display units."""
        part = Text()
        part.update_from(self)
        part.set_rotation(0)
        part.set_wrap(False)
        part.set_visible(True)
        part.set_figure(get_figure(self))
        if renderer is None:
            renderer = self._renderer  # ty: ignore[unresolved-attribute]
        width = 0.0
        for text in parts:
            part.set_text(text)
            if text:
                width = max(width, part.get_window_extent(renderer).width)
        return width

    def _get_wrapped_text(self) -> str:
        # matplotlib asks this private method for the lines, at each measurement
        # and draw; its own version wraps at the edge of the figure
        if not self.fits_cell() or self.wrap_width is None:
            return self.get_text()
        given = self.get_text().split("\n")
        # a cell as wide as its text keeps it on one line, whatever the rounding
        width = self.wrap_width + 1e-6
        if self.get_wrap():
            lines = [part for line in given for part in self._break(line, width)]
        else:
            lines = given
        most = self._max_lines
        if most is None:
            return "\n".join(lines)
        kept = lines[:most]
        cut = len(lines) > most
        shown = [
            self._shorten(line, width, cut and i == most - 1)
            for i, line in enumerate(kept)
        ]
        return "\n".join(shown)

    def _break(self, line: str, width: float) -> list[str]:
        """Break a line between words; a word wider than `width` keeps its line."""
        lines: list[str] = []
        for word in _words(line):
            longer = f"{lines[-1]} {word}" if lines else word
            if lines and self._measure([longer]) <= width:
                lines[-1] = longer
            else:
                lines.append(word)
        return lines or [""]

    def _shorten(self, line: str, width: float, cut: bool) -> str:
        """Return a line that fits `width`, with an ellipsis if text is left out."""
        if not cut and self._measure([line]) <= width:
            return line
        # the longest start that fits with the ellipsis, by bisection
        low, high = 0, len(line)
        while low < high:
            middle = (low + high + 1) // 2
            if self._measure([_start(line, middle)]) <= width:
                low = middle
            else:
                high = middle - 1
        return _start(line, low)


def _start(line: str, n: int) -> str:
    """Return the first `n` characters of a line and an ellipsis; no cut mathtext."""
    start = line[:n]
    if _open_math(start):
        start = start[: start.rindex("$")]
    return start.rstrip() + ELLIPSIS


def _open_math(text: str) -> bool:
    return (text.count("$") - text.count(r"\$")) % 2 == 1


def _words(line: str) -> list[str]:
    """Split a line at its spaces, but not inside mathtext."""
    words: list[str] = []
    for part in line.split(" "):
        if words and _open_math(words[-1]):
            words[-1] += f" {part}"
        else:
            words.append(part)
    # a lone dollar sign is no mathtext: the line then splits at every space
    result = line.split(" ") if words and _open_math(words[-1]) else words
    return result


def last_line(cell: Any, text: Text, renderer: Any) -> Bbox:
    """Return the drawn extent of the last line of a text in a cell."""
    # a cell places its text only when it draws, but a layout measures before
    place = getattr(cell, "_set_text_position", None)
    if place is not None:
        place(renderer)
    box = text.get_window_extent(renderer)
    # matplotlib asks this private method for the lines of a text
    *above, last = text._get_wrapped_text().split("\n")  # ty: ignore[unresolved-attribute]
    if not above or text.get_rotation():
        return box
    line = Text(text=last)
    line.update_from(text)
    line.set(wrap=False, visible=True)
    line.set_figure(get_figure(text))
    size = line.get_window_extent(renderer)
    # the lines are aligned with each other as the text is
    side = {"left": 0.0, "center": 0.5}.get(text.get_horizontalalignment(), 1.0)
    x0 = box.x0 + side * (box.width - size.width)
    return Bbox.from_bounds(x0, box.y0, size.width, size.height)


def use(text: Text) -> CellText:
    """Make the text artist of a cell a `CellText`, with all it holds."""
    # the cells of matplotlib and blume make their own Text; a new artist would
    # lose the links they set on it
    text.__class__ = CellText
    return text  # ty: ignore[invalid-return-type]


__all__: Sequence[str] = []
