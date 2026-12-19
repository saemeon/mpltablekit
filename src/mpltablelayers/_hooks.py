"""One layout hook per matplotlib or blume table.

A table places its cells in ``_update_positions``; the back-end table classes call
`run_hooks` right after it. `on_layout` registers a callback and adds an invisible
artist that lays the table out before anything else in the axes draws, so elements
placed from the cells never draw a frame late.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.artist import Artist

_HOOKS = "_mtl_layout_hooks"
_TRIGGER = "_mtl_layout_trigger"


class _LayoutTrigger(Artist):
    """Run a table's layout first when its axes draws."""

    zorder = float("-inf")

    def __init__(self, table) -> None:
        super().__init__()
        self._table = table
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        if self._table.get_visible():
            self._table._update_positions(renderer)


def on_layout(table, func: Callable[[], None]) -> None:
    """Run `func` each time `table` has placed its cells."""
    hooks = getattr(table, _HOOKS, None)
    if hooks is None:
        hooks = []
        setattr(table, _HOOKS, hooks)
        if not getattr(type(table), "_mtl_runs_hooks", False):
            msg = f"{type(table).__name__} does not run layout hooks"
            raise TypeError(msg)
        if table.axes is not None:
            trigger = _LayoutTrigger(table)
            table.axes.add_artist(trigger)
            setattr(table, _TRIGGER, trigger)
    hooks.append(func)


def remove(table) -> None:
    """Remove the layout trigger of `table` and forget its callbacks."""
    trigger = getattr(table, _TRIGGER, None)
    if trigger is not None and trigger.get_figure(root=False) is not None:
        trigger.remove()
    setattr(table, _HOOKS, [])


def run_hooks(table) -> None:
    """Run the callbacks of `table`; for table classes that call it themselves."""
    for func in getattr(table, _HOOKS, ()):
        func()
