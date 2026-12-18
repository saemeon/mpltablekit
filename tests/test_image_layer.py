"""Tests for the image layer and the `images` verb."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

RED = np.zeros((2, 4, 3))
RED[..., 0] = 1.0


@pytest.fixture
def t():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"a": [1, -2], "b": [3, 4]}, index=["x", "y"])
    table = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    yield table
    plt.close(fig)


def _extent(layer):
    return layer.artist.get_window_extent().extents


def _cell_box(sel):
    return sel.get_window_extent().extents


def _rgb_at(fig, xy):
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    x, y = xy
    # buffer rows count from the top, display y from the bottom
    row = pixels.shape[0] - 1 - int(round(y))
    return pixels[row, int(round(x)), :3]


def test_auto_aspect_fills_the_cell_box(t):
    cell = t.loc["x", "a"]
    layer = mtl.ImageLayer(cell, RED, aspect="auto")
    t.artist.axes.figure.canvas.draw()
    np.testing.assert_allclose(_extent(layer), _cell_box(cell), atol=0.5)


def test_equal_aspect_keeps_the_image_ratio_centred(t):
    cell = t.loc["x", "a"]
    layer = mtl.ImageLayer(cell, RED)
    t.artist.axes.figure.canvas.draw()
    x0, y0, x1, y1 = _cell_box(cell)
    w, h = x1 - x0, y1 - y0
    # image 4 wide, 2 high: ratio 2; the cell box decides which side touches
    if w / h > 2:
        iw, ih = 2 * h, h
    else:
        iw, ih = w, w / 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    expected = [cx - iw / 2, cy - ih / 2, cx + iw / 2, cy + ih / 2]
    np.testing.assert_allclose(_extent(layer), expected, atol=0.5)


def test_pad_grows_the_box_in_points(t):
    cell = t.loc["x", "a"]
    layer = mtl.ImageLayer(cell, RED, aspect="auto", pad=3.6)
    t.artist.axes.figure.canvas.draw()
    grow = 3.6 * 100 / 72  # 5 px at dpi 100
    x0, y0, x1, y1 = _cell_box(cell)
    np.testing.assert_allclose(
        _extent(layer), [x0 - grow, y0 - grow, x1 + grow, y1 + grow], atol=0.5
    )


def test_unknown_aspect_raises(t):
    with pytest.raises(ValueError, match="aspect"):
        mtl.ImageLayer(t.loc["x", "a"], RED, aspect="square")


def test_image_follows_a_resize(t):
    fig = t.artist.axes.figure
    cell = t.loc["x", "a"]
    layer = mtl.ImageLayer(cell, RED, aspect="auto")
    fig.canvas.draw()
    before = _extent(layer)
    fig.set_size_inches(6, 4)
    fig.canvas.draw()
    after = _extent(layer)
    assert not np.allclose(before, after)
    np.testing.assert_allclose(after, _cell_box(cell), atol=0.5)


def test_image_shows_above_the_cell_fills_after_a_resize(t):
    fig = t.artist.axes.figure
    cell = t.loc["x", "a"]
    t.loc[:, :].set(facecolor="#e3eef8")
    mtl.ImageLayer(cell, RED, aspect="auto")
    for size in [(4, 3), (6, 4)]:
        fig.set_size_inches(*size)
        fig.canvas.draw()
        x0, y0, x1, y1 = _cell_box(cell)
        # a point away from the centred cell text
        point = (x0 + 0.15 * (x1 - x0), y0 + 0.8 * (y1 - y0))
        np.testing.assert_array_equal(_rgb_at(fig, point), [255, 0, 0])


def test_zorder_lies_between_fills_and_cell_edges(t):
    layer = mtl.ImageLayer(t.loc["x", "a"], RED)
    assert mtl.FILL_ZORDER < layer.artist.get_zorder() < mtl.TABLE_ZORDER


def test_given_zorder_wins(t):
    layer = mtl.ImageLayer(t.loc["x", "a"], RED, zorder=4)
    assert layer.artist.get_zorder() == 4


def test_image_does_not_change_the_axes_limits(t):
    # autoscaling stays on: AxesImage.set_extent would set the limits to (0, 1)
    ax = t.artist.axes
    ax.plot([-4, 6], [-2, 3])
    ax.autoscale()
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    mtl.ImageLayer(t.loc["x", "a"], RED)
    t.artist.figure.canvas.draw()
    assert ax.get_xlim() == xlim
    assert ax.get_ylim() == ylim


def test_image_is_unclipped_on_the_table_axes(t):
    layer = mtl.ImageLayer(t.loc["x", "a"], RED, interpolation="nearest")
    im = layer.artist
    assert im.axes is t.artist.axes
    assert im in t.artist.axes.get_children()
    assert not im.get_clip_on()
    assert im.get_interpolation() == "nearest"


def test_layer_is_registered_with_label_image(t):
    layer = mtl.ImageLayer(t.loc["x", "a"], RED)
    assert layer.label == "image"
    assert list(t.layers["image"]) == [layer]
    assert layer.artist in t.artists


def test_remove_takes_the_image_away(t):
    layer = mtl.ImageLayer(t.loc["x", "a"], RED)
    im = layer.artist
    layer.remove()
    assert im not in t.artist.axes.get_children()
    assert layer not in list(t.layers)
    assert layer.artists == []


def test_image_from_a_path(t, tmp_path):
    path = tmp_path / "red.png"
    plt.imsave(path, RED)
    layer = mtl.ImageLayer(t.loc["x", "a"], path)
    assert layer.artist.get_size() == (2, 4)
    layer_str = mtl.ImageLayer(t.loc["y", "a"], str(path))
    assert layer_str.artist.get_size() == (2, 4)


# images: one image per cell by its value


@pytest.fixture
def codes():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"flag": ["r", "g", None, "z"]}, index=list("abcd"))
    table = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    yield table
    plt.close(fig)


GREEN = RED[..., [1, 0, 2]]


def test_images_picks_from_a_mapping(codes):
    group = codes.loc[:, "flag"].images({"r": RED, "g": GREEN}).layers[-1]
    assert isinstance(group, mtl.LayerGroup)
    assert group.label == "images"
    # "c" is missing and "z" is not in the mapping: no image
    assert len(group) == 2
    assert all(layer.label == "image" for layer in group)
    assert [layer.selection.positions for layer in group] == [
        codes.loc["a", "flag"].positions,
        codes.loc["b", "flag"].positions,
    ]
    np.testing.assert_array_equal(group[1].artist.get_array(), GREEN)


def test_images_takes_a_function_of_the_value(codes):
    seen = []

    def pick(value):
        seen.append(value)
        return None if value == "g" else RED

    group = mtl.images(codes.loc[:, "flag"], pick, aspect="auto", alpha=0.5).layers[-1]
    assert seen == ["r", "g", "z"]
    assert len(group) == 2
    assert all(layer.artist.get_alpha() == 0.5 for layer in group)
    assert list(codes.layers["images"]) == [group]
