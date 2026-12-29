"""The frame around a table's grid: title, subtitle, notes, footnotes and source."""

from __future__ import annotations

import weakref
from typing import TYPE_CHECKING, Any, cast

from .layers import TextLayer, _add_frame_text, _live, _move_frame_text

if TYPE_CHECKING:
    from matplotlib.text import Text

    from ._table import Table

__all__ = ["Frame"]


class Frame:
    """What surrounds the grid of a table: title, subtitle, notes, footnotes, source.

    Reach it as ``Table.frame``; each table has one frame. From the top down it
    holds the title, the subtitle, the notes above the table, the grid, the
    footnote list of `add_footnote` and the notes below the table (in the order
    added), and the source, always last. A title set with ``side="below"`` is a
    caption: it stands right below the grid, with its subtitle. Notes, the
    footnote list and the source wrap at the drawn width of the table,
    unless made with ``wrap=False``; an explicit line break stays. The
    title and the subtitle wrap only with ``wrap=True``.

    ``tight_layout`` measures wrapped texts at the table width before it lays
    out the figure; if the table then grows, call it twice.

    Parameters
    ----------
    table : Table
        Table to frame.
    """

    def __init__(self, table: Table) -> None:
        self._table = weakref.ref(table)

    @property
    def table(self) -> Table:
        """The framed table."""
        table = self._table()
        if table is None:
            raise ValueError("the table of this frame no longer exists")
        return table

    def _layers(self, *roles: str) -> list[TextLayer]:
        return [e.layer for e in _live(self.table) if e.role in roles]

    def _one(self, role: str) -> TextLayer | None:
        found = self._layers(role)
        return found[-1] if found else None

    @property
    def title(self) -> TextLayer | None:
        """The title layer, or None; see `set_title`."""
        return self._one("title")

    @property
    def subtitle(self) -> TextLayer | None:
        """The subtitle layer, or None; see `set_subtitle`."""
        return self._one("subtitle")

    @property
    def source(self) -> TextLayer | None:
        """The source layer, or None; see `set_source`."""
        return self._one("source")

    @property
    def notes(self) -> list[TextLayer]:
        """The note layers on both sides, in the order added.

        Notes of `add_note` and ``Table.add_note`` are included.
        """
        return self._layers("note")

    @property
    def footnotes(self) -> TextLayer | None:
        """The footnote list of `add_footnote`, or None if the table has none."""
        return self._one("footnotes")

    def set_title(
        self,
        text: str | None,
        *,
        loc: str = "left",
        pad: float = 4,
        wrap: bool = False,
        side: str = "above",
        **props: Any,
    ) -> TextLayer | None:
        """Set the title above or below the table, replacing an earlier one.

        Above, the title is the top line of the frame. Below, it is a caption: it
        stands right below the grid, before the notes and the source.

        Parameters
        ----------
        text : str or None
            Text of the title. If None, the title is removed.
        loc : {"left", "center", "right"}
            Alignment with the table's edges.
        pad : float
            Space between the title and the table (or the note below it), in
            points.
        wrap : bool
            If True, break lines between words at the table width. Off by
            default: ``tight_layout`` measures the title at the table width
            before the layout, often narrower, and keeps space for the extra
            lines.
        side : {"above", "below"}
            Side of the table. The subtitle moves with the title.
        **props
            Text properties, as ``Text.set``. Without them the title is bold, in
            a ``"large"`` font.

        Returns
        -------
        TextLayer or None
            The title layer, labelled ``"title"``; None if `text` is None.
        """
        props.setdefault("fontsize", "large")
        props.setdefault("fontweight", "bold")
        if side not in ("above", "below"):
            raise ValueError(f"side {side!r}: use 'above' or 'below'")
        layer = self._replace("title", side, text, loc, pad, wrap, props)
        if layer is not None:
            _move_frame_text(self.table, "subtitle", side)
        return layer

    def set_subtitle(
        self,
        text: str | None,
        *,
        loc: str = "left",
        pad: float = 4,
        wrap: bool = False,
        **props: Any,
    ) -> TextLayer | None:
        """Set the subtitle below the title, replacing an earlier one.

        It stands on the side of the title, above the table without one, whether
        it was set before or after the title.

        Parameters
        ----------
        text : str or None
            Text of the subtitle, e.g. the unit or the period. If None, the
            subtitle is removed.
        loc : {"left", "center", "right"}
            Alignment with the table's edges.
        pad : float
            Space between the subtitle and the text (or the table) on its inner
            side, in points.
        wrap : bool
            If True, break lines between words at the table width; see
            `set_title`.
        **props
            Text properties, as ``Text.set``. Without them the subtitle is grey,
            in a ``"medium"`` font.

        Returns
        -------
        TextLayer or None
            The subtitle layer, labelled ``"subtitle"``; None if `text` is None.
        """
        props.setdefault("fontsize", "medium")
        if "c" not in props:
            props.setdefault("color", "0.4")
        titles = [e.side for e in _live(self.table) if e.role == "title"]
        side = titles[-1] if titles else "above"
        return self._replace("subtitle", side, text, loc, pad, wrap, props)

    def set_source(
        self,
        text: str | None,
        *,
        loc: str = "left",
        pad: float = 4,
        wrap: bool = True,
        **props: Any,
    ) -> TextLayer | None:
        """Set the source line below the table, replacing an earlier one.

        The source is the last line of the frame, below the footnote list and the
        notes, whenever it was set.

        Parameters
        ----------
        text : str or None
            Text of the source, e.g. ``"Source: national accounts."``. If None,
            the source is removed.
        loc : {"left", "center", "right"}
            Alignment with the table's edges.
        pad : float
            Space between the source and the text above it, in points.
        wrap : bool
            If True, break lines between words at the table width.
        **props
            Text properties, as ``Text.set``. Without them the font is
            ``"small"``.

        Returns
        -------
        TextLayer or None
            The source layer, labelled ``"source"``; None if `text` is None.
        """
        return self._replace("source", "below", text, loc, pad, wrap, props)

    def add_note(
        self,
        text: str,
        *,
        side: str = "below",
        loc: str = "left",
        pad: float = 4,
        wrap: bool = True,
        **props: Any,
    ) -> TextLayer:
        """Add a note below or above the table.

        Notes on one side stack outward from the table in the order added; below
        the table, the footnote list of `add_footnote` takes its place among them
        in the same way. `add_note` does the same without wrapping.

        Parameters
        ----------
        text : str
            Text of the note.
        side : {"below", "above"}
            Side of the table.
        loc : {"left", "center", "right"}
            Alignment with the table's edges.
        pad : float
            Space between the note and the text before it (or the table), in
            points.
        wrap : bool
            If True, break lines between words at the table width.
        **props
            Text properties, as ``Text.set``. Without them the font is
            ``"small"``.

        Returns
        -------
        TextLayer
            The note layer, labelled ``"add_note"``.
        """
        if side not in ("below", "above"):
            raise ValueError(f"side {side!r}: use 'below' or 'above'")
        layer = _add_frame_text(self.table, text, "note", side, loc, pad, wrap, props)
        layer.set_label("add_note")
        return layer

    def _replace(
        self,
        role: str,
        side: str,
        text: str | None,
        loc: str,
        pad: float,
        wrap: bool,
        props: dict[str, Any],
    ) -> TextLayer | None:
        old = self._layers(role)
        layer = None
        if text is not None:
            # a wrong loc fails before the old text is removed
            layer = _add_frame_text(self.table, text, role, side, loc, pad, wrap, props)
            layer.set_label(role)
        for each in old:
            each.remove()
        return layer

    def __repr__(self) -> str:
        title, subtitle, source = self.title, self.subtitle, self.source
        parts = [
            f"title={cast('Text', title.artist).get_text()!r}" if title else None,
            f"subtitle={cast('Text', subtitle.artist).get_text()!r}"
            if subtitle
            else None,
            f"notes={len(self.notes)}" if self.notes else None,
            "footnotes" if self.footnotes else None,
            f"source={cast('Text', source.artist).get_text()!r}" if source else None,
        ]
        return f"Frame({', '.join(p for p in parts if p)})"


_FRAMES: weakref.WeakKeyDictionary[Table, Frame] = weakref.WeakKeyDictionary()


def frame_of(table: Table) -> Frame:
    """Return the frame of a table, made at first use."""
    frame = _FRAMES.get(table)
    if frame is None:
        frame = _FRAMES[table] = Frame(table)
    return frame
