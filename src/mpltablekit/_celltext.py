"""Texts that wrap at the width of their cells instead of the figure's edge.

`CellText` is the text of a cell, or of a label over several cells. The layout
gives it the free width of its cells (``wrap_width``); the text breaks its lines
to that width each time it is measured or drawn. The string stays as given.

A text can have parts with looks of their own. `mplfigurekit.RichText` measures,
breaks and draws those; a text of one look is drawn by matplotlib.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, cast

import mplfigurekit as mfk
from matplotlib.patches import Patch
from matplotlib.text import Text
from matplotlib.transforms import Bbox

from ._backend import get_figure
from ._sizes import has_parts

if TYPE_CHECKING:
    from .layers import Content

ELLIPSIS = "\N{HORIZONTAL ELLIPSIS}"


class CellText(mfk.RichText):
    """A text that wraps, and is cut, at the width of its cells."""

    #: Free width of the cells, in display units; None before the first layout.
    wrap_width: float | None = None
    _max_lines: int | None = None

    @property
    def line_width(self) -> float:  # ty: ignore[incompatible-property-override]
        """Width at which a text with parts breaks, in points."""
        if self.wrap_width is None:
            return math.inf
        # a cell as wide as its text keeps it on one line, whatever the rounding
        return (self.wrap_width + 1e-6) * 72 / get_figure(self).dpi

    def set_text(self, s: Any) -> None:
        """Set the text: a string, or a list of parts as `mplfigurekit.RichText`."""
        super().set_text(s)
        if isinstance(s, list | tuple) and not has_parts(self):
            # no part has a look, so matplotlib can draw it
            super().set_text(self.get_text())

    def get_window_extent(self, renderer: Any = None, dpi: Any = None) -> Bbox:
        """Return the box of the text as shown, in display units."""
        cut = self._cut(renderer)
        if cut is not None:
            return cut.get_window_extent(renderer, dpi)
        return super().get_window_extent(renderer, dpi)

    def get_lines(self, renderer: Any = None) -> list[Any]:
        """Return the lines of the text as shown; see `mplfigurekit.RichText`."""
        cut = self._cut(renderer)
        return super().get_lines(renderer) if cut is None else cut.get_lines(renderer)

    def draw(self, renderer: Any) -> None:
        """Draw the text."""
        cut = self._cut(renderer)
        if cut is None:
            super().draw(renderer)
            return
        cut.draw(renderer)
        self.stale = False

    def _cut(self, renderer: Any) -> mfk.RichText | None:
        """Return the text with parts as `max_lines` cuts it; None if it is whole."""
        most = self._max_lines
        if (
            most is None
            or self.wrap_width is None
            or not (has_parts(self) and self.get_visible() and self.fits_cell())
        ):
            return None
        width = self.wrap_width + 1e-6
        lines = [line.parts for line in super().get_lines(renderer)]
        kept = [
            self._shorten_parts(
                line, width, len(lines) > most and i == most - 1, renderer
            )
            for i, line in enumerate(lines[:most])
        ]
        if kept == lines:
            return None
        content = kept[0]
        for line in kept[1:]:
            content = [*content, "\n", *line]
        return _copy(self, content)

    def _shorten_parts(
        self, line: list[Any], width: float, cut: bool, renderer: Any
    ) -> list[Any]:
        """Return a line that fits `width`, with an ellipsis if text is left out."""

        def fits(parts: list[Any]) -> bool:
            return _copy(self, parts).get_window_extent(renderer).width <= width

        if not cut and fits(line):
            return line
        letters = "".join(text for text, _ in line)
        n = _most(len(letters), lambda n: fits(_start_parts(line, n)))
        return _start_parts(line, n)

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
        if has_parts(self):
            return self.get_min_width(renderer)
        words = [w for line in self.get_text().split("\n") for w in _words(line)]
        return self._measure(words, renderer)

    def full_width(self, renderer: Any) -> float:
        """Return the width the text needs if it does not break, in display units."""
        if has_parts(self):
            return _copy(self, self.get_parts()).get_window_extent(renderer).width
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
        n = _most(len(line), lambda n: self._measure([_start(line, n)]) <= width)
        return _start(line, n)


def _most(size: int, fits: Callable[[int], bool]) -> int:
    """Return the largest number up to `size` that fits, by bisection; 0 if none."""
    low, high = 0, size
    while low < high:
        middle = (low + high + 1) // 2
        if fits(middle):
            low = middle
        else:
            high = middle - 1
    return low


def _start(line: str, n: int) -> str:
    """Return the first `n` characters of a line and an ellipsis; no cut mathtext."""
    start = line[:n]
    if _open_math(start):
        start = start[: start.rindex("$")]
    return start.rstrip() + ELLIPSIS


def _start_parts(line: list[Any], n: int) -> list[Any]:
    """Return the first `n` letters of a line of parts and an ellipsis."""
    left = len(_start("".join(text for text, _ in line), n)) - len(ELLIPSIS)
    kept = []
    for text, look in line:
        if left <= 0:
            break
        kept.append((text[:left], look))
        left -= len(text)
    # the ellipsis looks as the word it cuts
    text, look = kept.pop() if kept else ("", line[0][1])
    return [*kept, (text + ELLIPSIS, look)]


def get_content(text: Text) -> Content:
    """Return a text as `Text.set_text` of its class takes it: with its parts."""
    if has_parts(text):
        return cast(mfk.RichText, text).get_parts()
    return text.get_text()


def get_tail(text: Text, at: int) -> Text:
    """Return a copy of a text with only its letters from a position on."""
    if not has_parts(text):
        return _copy(text, text.get_text()[at:])
    parts = []
    for letters, look in cast(mfk.RichText, text).get_parts():
        parts.append((letters[at:], look))
        at = max(at - len(letters), 0)
    return _copy(text, parts)


def _copy(text: Text, content: Any) -> mfk.RichText:
    """Return a text that looks as another one and does not wrap."""
    made = mfk.RichText(*text.get_position())
    made.update_from(text)
    # what `update_from` leaves out; matplotlib 3.10 has no font features
    for name in ("fontfeatures", "gid", "language", "parse_math", "snap", "url"):
        if hasattr(text, f"get_{name}"):
            made.set(**{name: getattr(text, f"get_{name}")()})
    if (patch := text.get_bbox_patch()) is not None:
        made.set_bbox({"boxstyle": patch.get_boxstyle()})
        cast(Patch, made.get_bbox_patch()).update_from(patch)
    made.set_figure(get_figure(text))
    made.set_text(content)
    return made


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
    turned = bool(text.get_rotation()) and "\n" in text.get_text()
    if text.get_text() and (has_parts(text) or turned and isinstance(text, CellText)):
        return cast(mfk.RichText, text).get_lines(renderer)[-1].box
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
