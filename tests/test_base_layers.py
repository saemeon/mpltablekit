"""Tests for the base layers: live groups, labels, the registry and the refit."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.lines import Line2D

import mpltablelayers as mtl

matplotlib.use("Agg")


@pytest.fixture
def t():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"a": [1, -2], "b": [3, 4]}, index=["x", "y"])
    table = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    yield table
    plt.close(fig)


def _hooks(t):
    return getattr(t.artist, "_mtl_layout_hooks", [])


# LayerGroup: a live sequence of layers


def test_group_is_a_sequence_of_its_layers(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    assert len(group) == 4
    assert list(group) == group.layers
    assert group[0] is group.layers[0]
    assert group[-1] is group.layers[3]
    part = group[1:3]
    assert isinstance(part, mtl.LayerGroup)
    assert list(part) == group.layers[1:3]


def test_a_slice_does_not_take_the_layers(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    part = group[:2]
    assert all(layer.parent is group for layer in part)
    assert len(group) == 4


def test_group_artists_are_live(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    first = group[0]
    first.remove()
    assert len(group) == 3
    assert len(group.artists) == 3
    assert all(a.get_figure(root=False) is not None for a in group.artists)
    assert first.parent is None


def test_children_know_their_group(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    assert all(layer.parent is group for layer in group)
    assert group.parent is t.layers


def test_add_moves_a_layer_into_the_group(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    line = t.loc["x", "a"].rule().layers[-1]
    assert line.parent is t.layers
    group.add(line)
    assert line.parent is group
    assert group[-1] is line
    assert line not in list(t.layers)
    assert len(group.artists) == 5


def test_remove_of_a_group_removes_every_layer(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    artists = group.artists
    group.remove()
    assert all(a.get_figure(root=False) is None for a in artists)
    assert group not in list(t.layers)
    assert len(group) == 0


# Labels


def test_layer_label_is_set_and_read(t):
    layer = mtl.Layer(t.loc["x", "a"], [Line2D([0, 1], [0, 1])], label="mine")
    assert layer.get_label() == "mine"
    layer.set_label("other")
    assert layer.label == "other"
    assert mtl.Layer(t.loc["x", "a"], []).get_label() == ""


def test_verbs_label_their_layers(t):
    t.loc["x", :].shade()
    t.loc[:, "a"].outline()
    t.loc["x", "a"].add_badge("new")
    assert t.layers.labels == ["shade", "outline", "add_badge"]


def test_a_label_selects_the_outermost_layers(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    t.loc["x", "a"].rule()
    shades = t.layers["shade"]
    assert list(shades) == [group]
    assert len(t.layers["rule"]) == 1
    assert len(t.layers["missing"]) == 0


def test_data_bars_label_bars_and_zero_lines(t):
    group = t.loc[:, :].data_bars().layers[-1]
    assert group.get_label() == "data_bars"
    assert len(group["bars"]) == 4
    assert len(group["zero_lines"]) == 4
    assert group.labels == ["bars", "zero_lines"]


# Table registry


def test_table_layers_hold_the_layers_in_the_order_added(t):
    a = t.loc["x", :].shade().layers[-1]
    b = t.loc["y", :].outline().layers[-1]
    assert list(t.layers) == [a, b]
    assert t.layers[-1] is b
    b.remove()
    assert list(t.layers) == [a]


def test_table_artists_hold_each_artist_once(t):
    group = t.loc[:, :].shade(per="cell").layers[-1]
    artists = t.artists
    assert len({id(a) for a in artists}) == len(artists)
    assert all(a in artists for a in group.artists)


def test_heat_mappable_is_reachable_through_the_table(t):
    group = t.loc[:, :].heat().layers[-1]
    assert t.layers["heat"][-1].mappable is group.mappable


# Refit


class _Counter(mtl.Layer):
    def __init__(self, selection):
        super().__init__(selection, [])
        self.calls = 0

    def update_positions(self):
        self.calls += 1


def test_table_calls_update_positions_at_each_layout(t):
    layer = _Counter(t.loc["x", "a"])
    fig = t.artist.figure
    fig.canvas.draw()
    first = layer.calls
    assert first >= 1
    fig.canvas.draw()
    assert layer.calls > first


def test_removed_layer_is_not_refit(t):
    layer = _Counter(t.loc["x", "a"])
    layer.remove()
    t.artist.figure.canvas.draw()
    assert layer.calls == 0


def test_layers_register_no_layout_hook_of_their_own(t):
    before = len(_hooks(t))
    t.loc[:, :].outline("round")
    (t.loc[["x"], ["a"]] | t.loc[["y"], ["b"]]).outline(per="region")
    t.add_note("a note")
    t.loc[:, :].add_row_axes()
    assert len(_hooks(t)) == before


def test_round_outline_follows_a_resize(t):
    # without pad, the outline's box is the box of the cells, after any resize
    sel = t.loc[:, :]
    layer = sel.outline("round").layers[-1]
    fig = t.artist.figure
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    box = sel.get_window_extent()
    np.testing.assert_allclose(layer.artist.get_extents().bounds, box.bounds, atol=1)


def test_notes_stack_below_the_table(t):
    first = t.add_note("first")
    second = t.add_note("second")
    t.artist.figure.canvas.draw()
    top = first.artist.get_window_extent().y0
    assert second.artist.get_window_extent().y1 <= top + 1e-6
    first.remove()
    t.artist.figure.canvas.draw()
    table_bottom = t.cells[:, :].get_window_extent().y0
    assert second.artist.get_window_extent().y1 <= table_bottom
    assert second.artist.get_window_extent().y1 > top
