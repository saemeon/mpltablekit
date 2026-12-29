"""Padding of a cell text on each side: pad_left, pad_right, pad_top, pad_bottom."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablekit as mtk

DPI = 100
EM = 10 / 72 * DPI  # a font of 10 points, in pixels


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


@pytest.fixture(params=["matplotlib", "blume"])
def draw(request):
    if request.param == "blume":
        pytest.importorskip("blume")

    def _draw(data=None, **kwargs):
        fig, ax = plt.subplots(figsize=(6, 4), dpi=DPI)
        ax.axis("off")
        if data is None:
            data = pd.DataFrame({"a": ["one", "two"], "b": ["1", "2"]})
        kwargs = {"fontsize": 10, "backend": request.param, **kwargs}
        return fig, mtk.table(data, ax=ax, **kwargs)

    return _draw


def boxes(fig, sel):
    """Return the drawn box of a cell and of its text."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    row, col = sel.positions[0]
    text = sel.get_table()._shown_text(row, col)
    return sel.get_window_extent(), text.get_window_extent(renderer)


@pytest.mark.parametrize(("ha", "side"), [("left", "pad_left"), ("right", "pad_right")])
def test_a_side_pad_is_the_distance_to_that_edge(draw, ha, side):
    fig, t = draw()
    sel = t.loc[0, "a"].set(ha=ha, **{side: 1.5})
    cell, text = boxes(fig, sel)
    gap = text.x0 - cell.x0 if ha == "left" else cell.x1 - text.x1
    assert gap == pytest.approx(1.5 * EM, abs=1.1)


def test_a_side_pad_leaves_the_other_side(draw):
    gaps = []
    for props in ({"pad": 0.3}, {"pad": 0.3, "pad_left": 3}):
        fig, t = draw()
        cell, text = boxes(fig, t.loc[0, "a"].set(ha="right", **props))
        gaps.append(cell.x1 - text.x1)
    assert gaps[0] == pytest.approx(gaps[1], abs=0.6)


def test_a_centred_text_stands_in_the_middle_of_the_free_room(draw):
    fig, t = draw()
    cell, text = boxes(fig, t.loc[0, "a"].set(ha="center", pad_left=2, pad_right=0))
    shift = (text.x0 + text.x1 - cell.x0 - cell.x1) / 2
    assert shift == pytest.approx(EM, abs=1.1)


def test_a_label_column_grows_by_its_side_pads(draw):
    widths = []
    for props in ({"pad": 0.5}, {"pad": 0.5, "pad_left": 2.5}, {"pad_right": 1.5}):
        fig, t = draw()
        t.labels[:].set(**{"pad": 0.5, **props})
        fig.canvas.draw()
        widths.append(t.labels[:].get_window_extent().width)
    assert widths[1] - widths[0] == pytest.approx(2 * EM, abs=0.1)
    assert widths[2] - widths[0] == pytest.approx(EM, abs=0.1)


def test_pad_set_later_replaces_the_side_pads(draw):
    fig, t = draw()
    sel = t.loc[0, "a"].set(ha="left", pad_left=3).set(pad=0.5)
    cell, text = boxes(fig, sel)
    assert text.x0 - cell.x0 == pytest.approx(0.5 * EM, abs=1.1)


def test_vertical_pads_grow_the_row(draw):
    fig, t = draw()
    t.loc[0, "a"].set(pad_top=0.5, pad_bottom=0.75)
    padded, _ = boxes(fig, t.loc[0, "a"])
    other, _ = boxes(fig, t.loc[1, "a"])
    # a line counts for one em
    assert padded.height == pytest.approx(2.25 * EM, abs=0.1)
    assert other.height == pytest.approx(1.2 * EM, abs=0.1)


def test_small_vertical_pads_do_not_shrink_the_row(draw):
    fig, t = draw()
    t.loc[0, "a"].set(pad_top=0, pad_bottom=0)
    cell, _ = boxes(fig, t.loc[0, "a"])
    assert cell.height == pytest.approx(1.2 * EM, abs=0.1)


def test_a_set_height_holds_if_it_is_enough(draw):
    fig, t = draw()
    t.loc[0, "a"].set(pad_top=0.5, pad_bottom=0.5, height=3)
    cell, _ = boxes(fig, t.loc[0, "a"])
    assert cell.height == pytest.approx(3.6 * EM, abs=0.1)


@pytest.mark.parametrize(("va", "side"), [("top", "pad_top"), ("bottom", "pad_bottom")])
def test_a_vertical_pad_is_the_distance_to_that_edge(draw, va, side):
    fig, t = draw()
    sel = t.loc[0, "a"].set(va=va, height=4, **{side: 1})
    cell, text = boxes(fig, sel)
    gap = cell.y1 - text.y1 if va == "top" else text.y0 - cell.y0
    assert gap == pytest.approx(EM, abs=1.1)


def test_unequal_vertical_pads_move_a_centred_text(draw):
    places = []
    for props in ({}, {"pad_top": 1.5, "pad_bottom": 0.5}):
        fig, t = draw()
        cell, text = boxes(fig, t.loc[0, "a"].set(height=4, **props))
        places.append((text.y0 + text.y1 - cell.y0 - cell.y1) / 2)
    assert places[1] - places[0] == pytest.approx(-0.5 * EM, abs=0.1)


def test_a_wrapped_text_keeps_its_pads(draw):
    heights = []
    for props in ({}, {"pad_top": 1.25, "pad_bottom": 0.25}):
        fig, t = draw()
        sel = t.loc[0, "a"].set(text="one two three four", wrap=True, width=5, **props)
        cell, text = boxes(fig, sel)
        assert cell.y0 - 0.1 <= text.y0 < text.y1 <= cell.y1 + 0.1
        heights.append(cell.height)
    # a wrapped text keeps 0.25 em at each end without a pad
    assert heights[1] - heights[0] == pytest.approx(EM, abs=0.1)


def test_a_wrapped_text_breaks_inside_its_side_pads(draw):
    fig, t = draw()
    sel = t.loc[0, "a"].set(
        text="one two three four",
        wrap=True,
        width=8,
        ha="left",
        pad_left=2,
        pad_right=1,
    )
    cell, text = boxes(fig, sel)
    assert text.x0 == pytest.approx(cell.x0 + 2 * EM, abs=1.1)
    assert text.x1 <= cell.x1 - EM + 1.1


def test_a_label_over_several_columns_keeps_the_pads(draw):
    columns = pd.MultiIndex.from_tuples([("G", "a"), ("G", "b")])
    fig, t = draw(pd.DataFrame([[1, 2]], columns=columns), header=mtk.HeaderStyle())
    sel = t.header[0, :].set(ha="left", va="top", pad_left=1, pad_top=0.5, pad_bottom=1)
    cell, text = boxes(fig, sel)
    whole = t.header[0, ["G"]].get_window_extent()
    assert text.x0 - whole.x0 == pytest.approx(EM, abs=1.1)
    assert cell.y1 - text.y1 == pytest.approx(0.5 * EM, abs=1.1)
    assert cell.height == pytest.approx(2.5 * EM, abs=0.1)


def test_a_content_layer_gets_the_pads(draw):
    sizes = []
    for props in ({}, {"pad_left": 1, "pad_right": 1, "pad_top": 1, "pad_bottom": 1}):
        fig, t = draw()
        t.labels[:].set(pad=0, **props)
        mtk.TextLayer(t.labels[0], "long label", in_layout=True)
        fig.canvas.draw()
        sizes.append(t.labels[0].get_window_extent())
    assert sizes[1].width - sizes[0].width == pytest.approx(2 * EM, abs=0.1)
    assert sizes[1].height == pytest.approx(3 * EM, abs=0.1)


def test_span_keeps_a_side_pad(draw):
    fig, t = draw()
    t.loc[0, "a"].set(pad_left=2)
    t.loc[0, :].span(ha="left")
    fig.canvas.draw()
    _, text = t.layers["span"][-1].artists
    x0 = text.get_window_extent(fig.canvas.get_renderer()).x0
    assert x0 - t.loc[0, "a"].get_window_extent().x0 == pytest.approx(2 * EM, abs=1.1)


@pytest.mark.parametrize("side", ["left", "right", "top", "bottom"])
def test_plottable_refuses_side_pads(side):
    plottable = pytest.importorskip("plottable")
    _, ax = plt.subplots()
    t = mtk.Table.wrap(plottable.Table(pd.DataFrame({"a": [1]}), ax=ax))
    with pytest.raises(NotImplementedError, match=f"pad_{side}"):
        t.cells[1, 1].set(**{f"pad_{side}": 1})


def test_the_automatic_font_size_leaves_room_for_the_pads(draw):
    fig, t = draw(pd.DataFrame({"a": ["a long text " * 4], "b": ["x"]}), fontsize=None)
    sel = t.loc[0, "a"].set(ha="left", pad_left=2, pad_right=3)
    cell, text = boxes(fig, sel)
    em = t._shown_text(*sel.positions[0]).get_fontsize() / 72 * DPI
    assert em < EM
    assert text.x0 - cell.x0 == pytest.approx(2 * em, abs=1.1)
    assert cell.x1 - text.x1 >= 3 * em - 2


def test_none_takes_a_side_pad_back(draw):
    fig, t = draw()
    sel = t.loc[0, "a"].set(ha="left", pad=0.5, pad_left=3).set(pad_left=None)
    cell, text = boxes(fig, sel)
    assert text.x0 - cell.x0 == pytest.approx(0.5 * EM, abs=1.1)
