"""Tests for the verb toolkit: what a user's verb needs, from the public names."""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.lines import Line2D

import mpltablelayers as mtl

matplotlib.use("Agg")


@pytest.fixture
def t():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame(
        {"a": [1, 2, 3], "b": [4, 5, 6], "c": [7, 8, 9]}, index=["x", "y", "z"]
    )
    table = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    yield table
    plt.close(fig)


# Drawn grid: row 0 is the header, rows 1-3 are x, y, z; column 0 holds the
# labels, columns 1-3 are a, b, c.


def test_split_by_block_gives_the_blocks(t):
    # cells (1, 1) (1, 2) and (3, 3): two blocks, in reading order
    sel = t.cells[[1], [1, 2]] | t.cells[[3], [3]]
    parts = sel.split("block")
    assert [p.positions for p in parts] == [((1, 1), (1, 2)), ((3, 3),)]
    assert all(isinstance(p, mtl.Selection) and p.table is t for p in parts)


def test_split_by_cell_gives_each_cell(t):
    sel = t.cells[[1], [1, 2]]
    assert [p.positions for p in sel.split("cell")] == [((1, 1),), ((1, 2),)]


def test_split_into_one_part_gives_the_selection(t):
    sel = t.cells[[1], [1, 2]] | t.cells[[3], [3]]
    assert sel.split("box") == [sel]
    block = t.cells[1:3, 1:3]
    assert block.split("block") == [block]


def test_split_refuses_another_per(t):
    with pytest.raises(ValueError, match="per 'row': use one of 'block', 'cell'"):
        t.cells[1, 1].split("row")


def test_refuse_per(t):
    mtl.refuse_per("my_verb", {"color": "red"})
    with pytest.raises(TypeError, match="my_verb draws one shape"):
        mtl.refuse_per("my_verb", {"per": "cell"})


def test_getters_give_the_table_axes_and_figure(t):
    sel = t.loc["x", "a"]
    assert sel.get_table() is t
    assert sel.get_axes() is t.artist.axes
    assert sel.get_figure() is t.artist.axes.figure


def test_getters_refuse_an_unbound_selection(t):
    sel = mtl.Selection(t.spec, ((1, 1),))
    for getter in (sel.get_table, sel.get_axes, sel.get_figure):
        with pytest.raises(ValueError, match="not bound to a drawn table"):
            getter()


def test_layer_places_a_new_artist(t):
    sel = t.loc["x", "a"]
    line = Line2D([0, 1], [0, 1], transform=sel.transform)
    layer = mtl.Layer(sel, [line])
    assert line.axes is sel.get_axes()
    assert line in sel.get_axes().get_children()
    assert line.get_clip_on() is False
    assert line.get_transform() is sel.transform
    assert line in t.artists
    layer.remove()
    assert line not in sel.get_axes().get_children()


def test_layer_keeps_a_placed_artist_as_it_is(t):
    sel = t.loc["x", "a"]
    ax = sel.get_axes()
    line = ax.add_artist(Line2D([0, 1], [0, 1], transform=sel.transform))
    mtl.Layer(sel, [line])
    assert line.get_clip_on() is True
    assert ax.get_children().count(line) == 1


def test_bands_keep_their_order():
    # values from the drawing order in devdocs/memory.md
    bands = [
        mtl.FILL_ZORDER,
        mtl.TABLE_ZORDER,
        mtl.SPAN_ZORDER,
        mtl.HEADER_RULE_ZORDER,
        mtl.OUTLINE_ZORDER,
        mtl.TEXT_ZORDER,
    ]
    assert bands == pytest.approx([0.5, 2.5, 2.55, 2.6, 2.7, 3])


def test_builtin_verbs_draw_on_the_bands(t):
    sel = t.loc["x", "a"]
    assert mtl.span(sel).layers[0].artist.get_zorder() == mtl.SPAN_ZORDER
    assert mtl.rule(sel).layers[-1].artist.get_zorder() == mtl.OUTLINE_ZORDER
    assert mtl.outline(sel).layers[-1].artist.get_zorder() == mtl.OUTLINE_ZORDER
    assert mtl.TextLayer(sel, "a").artist.get_zorder() == mtl.TEXT_ZORDER
