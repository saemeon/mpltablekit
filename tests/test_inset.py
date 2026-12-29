"""`Selection.inset` and `two_line`: a part of a cell, and a second line in it."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk

PT = 100 / 72


@pytest.fixture
def t():
    data = pd.DataFrame({"a": [1.0, 2.0], "b": ["x", None]}, index=["r", "s"])
    fig, ax = plt.subplots(figsize=(5, 3), dpi=100)
    ax.axis("off")
    yield mtk.table(data, ax=ax, fontsize=10)
    plt.close(fig)


@pytest.mark.parametrize(
    ("loc", "x", "y"),
    [
        ("lower left", 0, 0),
        ("upper right", 1, 1),
        ("left", 0, 0.5),
        ("center", 0.5, 0.5),
        ("upper center", 0.5, 1),
    ],
)
def test_inset_has_its_size_at_its_place(t, loc, x, y):
    cell = t.loc["r", "a"]
    whole = cell.get_window_extent()
    part = cell.inset(8, 6, loc, pad=2).get_window_extent()
    assert (part.width, part.height) == pytest.approx((8 * PT, 6 * PT))
    free = (whole.width - 12 * PT, whole.height - 10 * PT)
    expected = (whole.x0 + 2 * PT + x * free[0], whole.y0 + 2 * PT + y * free[1])
    assert (part.x0, part.y0) == pytest.approx(expected)


def test_inset_without_a_size_is_the_cell_less_the_pad(t):
    cell = t.loc["r", "a"]
    whole = cell.get_window_extent().get_points()
    part = cell.inset(pad=(3, 1)).get_window_extent().get_points()
    np.testing.assert_allclose(part - whole, np.array([[3, 1], [-3, -1]]) * PT)


def test_a_verb_per_cell_draws_in_the_part_of_each_cell(t):
    t.loc[:, "a"].inset(4, loc="left").heat()
    fig = t.artist.figure
    # it follows the cells and the dpi
    fig.set_size_inches(7, 4)
    fig.set_dpi(200)
    fig.canvas.draw()
    for layer, row in zip(t.layers["heat"][-1], ["r", "s"], strict=True):
        patch, cell = (
            each.get_window_extent() for each in (layer.artist, t.loc[row, "a"])
        )
        assert (patch.x0, patch.height) == pytest.approx((cell.x0, cell.height))
        assert patch.width == pytest.approx(4 * 200 / 72)


def test_inset_refuses_an_unknown_loc_and_a_second_inset(t):
    with pytest.raises(ValueError, match="loc 'top'"):
        t.body.inset(loc="top")
    with pytest.raises(ValueError, match="is an inset"):
        t.body.inset(4).inset(2)


def _second(t):
    layers = t.layers["two_line"][-1]
    return [each.box.get_children()[1].get_text() for each in layers]


@pytest.mark.parametrize(
    ("second", "expected"),
    [
        ("same", ["same", "same"]),
        (["one", None], ["one"]),
        (pd.Series(["one", ""]), ["one"]),
        ({1.0: "one"}, ["one"]),
        (lambda v: f"{v:.0f}!", ["1!", "2!"]),
    ],
)
def test_two_line_takes_a_text_a_sequence_a_mapping_or_a_function(t, second, expected):
    t.loc[:, "a"].two_line(second)
    assert _second(t) == expected


def test_two_line_makes_room_and_follows_the_alignment(t):
    before = t.loc["r", "a"].get_window_extent().height
    t.loc["r", "a"].set(ha="right").two_line("a much longer second line")
    t.artist.figure.canvas.draw()
    cell = t.loc["r", "a"].get_window_extent()
    assert cell.height > 1.5 * before
    first, second = t.layers["two_line"][-1][0].box.get_children()
    boxes = [each.get_window_extent() for each in (first, second)]
    assert boxes[0].y0 >= boxes[1].y1
    assert cell.x0 < boxes[1].x0 and boxes[1].x1 < cell.x1
    # both lines end at the same right edge
    assert boxes[0].x1 == pytest.approx(boxes[1].x1, abs=0.5)


def test_two_line_refuses_a_wrong_length_and_a_later_text_key(t):
    with pytest.raises(ValueError, match="holds 1 texts"):
        t.loc[:, "a"].two_line(["one"])
    t.loc[:, "a"].two_line("same")
    with pytest.raises(ValueError, match="two_line"):
        t.loc[:, "a"].bold()
