"""Content layers: layers in the table layout make room for themselves.

Figures are 4 x 3 in at 100 dpi with an axes that fills the figure. One point is
100 / 72 px. The base row height is 1.2 em; an em is the table's font size.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk

matplotlib.use("Agg")

PX = 100 / 72  # pixels per point at 100 dpi
DATA = pd.DataFrame(
    {"a": [1.5, 2.0, 3.0], "b": [4.0, 5.0, 6.0]}, index=["one", "two", "three"]
)
# a 3:2 image: 2 pixel rows, 3 pixel columns
FLAG = np.zeros((2, 3, 3))


@pytest.fixture
def make():
    figures = []

    def _make(data=DATA, backend="matplotlib", **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        kwargs.setdefault("fontsize", 10)
        t = mtk.table(data, ax=ax, backend=backend, **kwargs)
        figures.append(fig)
        return t, fig

    yield _make
    for fig in figures:
        plt.close(fig)


def _sizes(t, fig):
    fig.canvas.draw()
    sizes = t.backend.sizes
    return list(sizes.rows_px), list(sizes.cols_px)


def test_one_line_text_at_its_own_font_size_sets_the_row_height(make):
    t, fig = make()
    mtk.TextLayer(t.loc["two", "a"], "big", fontsize=20, in_layout=True)
    rows, _ = _sizes(t, fig)
    # 1.2 em of the layer's 20 pt font, the other rows 1.2 em of 10 pt
    assert rows[2] == pytest.approx(1.2 * 20 * PX)
    assert rows[1] == pytest.approx(1.2 * 10 * PX)
    assert rows[3] == pytest.approx(1.2 * 10 * PX)


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
def test_two_line_text_grows_its_row_as_a_cell_text(make, backend):
    pytest.importorskip(backend)
    t, fig = make(backend=backend)
    t.loc["two", "a"].set(text="top\nbottom")
    expected, _ = _sizes(t, fig)
    u, fig = make(backend=backend)
    mtk.TextLayer(u.loc["two", "a"], "top\nbottom", in_layout=True)
    rows, _ = _sizes(u, fig)
    assert rows[2] > 1.2 * 10 * PX
    assert rows == pytest.approx(expected)


def test_label_column_fits_the_content_not_the_hidden_text(make):
    t, fig = make()
    t.labels["one"].set(text="a much longer label text")
    _, wide = _sizes(t, fig)
    mtk.TextLayer(t.labels["one"], "one", in_layout=True)
    _, cols = _sizes(t, fig)
    u, fig = make()
    _, plain = _sizes(u, fig)
    # the hidden long text needs no room; the content "one" needs what "one" does
    assert cols[0] < wide[0]
    assert cols[0] == pytest.approx(plain[0])


def test_data_column_with_a_fixed_font_fits_the_content(make):
    t, fig = make()
    text = "content wider than an equal share"
    t.loc["one", "a"].set(text=text)
    _, expected = _sizes(t, fig)
    u, fig = make()
    mtk.TextLayer(u.loc["one", "a"], text, in_layout=True)
    _, cols = _sizes(u, fig)
    assert cols[1] > (400 - cols[0]) / 2
    assert cols == pytest.approx(expected)


def test_image_column_is_as_wide_as_the_image_at_the_set_row_height(make):
    data = pd.DataFrame(np.ones((2, 6)), columns=list("abcdef"), index=["x", "y"])
    t, fig = make(data=data)
    t.rows["x"].set(height=4)
    mtk.ImageLayer(t.loc["x", "a"], FLAG, in_layout=True)
    rows, cols = _sizes(t, fig)
    # set row height 4 x 1.2 em of 10 pt; a 3:2 image is 1.5 times as wide
    assert rows[1] == pytest.approx(4 * 1.2 * 10 * PX)
    assert cols[1] == pytest.approx(1.5 * 4 * 1.2 * 10 * PX)


def test_image_pad_counts_for_the_width(make):
    data = pd.DataFrame(np.ones((2, 6)), columns=list("abcdef"), index=["x", "y"])
    t, fig = make(data=data)
    t.rows["x"].set(height=4)
    mtk.ImageLayer(t.loc["x", "a"], FLAG, pad=-2, in_layout=True)
    _, cols = _sizes(t, fig)
    # image height: row less 2 pt on each side; the cell adds 2 pt on each side
    image_height = 4 * 1.2 * 10 * PX - 4 * PX
    assert cols[1] == pytest.approx(1.5 * image_height + 4 * PX)


def test_auto_aspect_image_needs_no_room(make):
    t, fig = make()
    expected = _sizes(t, fig)
    mtk.ImageLayer(t.loc["one", "a"], FLAG, aspect="auto", in_layout=True)
    assert np.concatenate(_sizes(t, fig)) == pytest.approx(np.concatenate(expected))


def test_layer_outside_the_layout_changes_no_size(make):
    t, fig = make()
    expected = _sizes(t, fig)
    layer = mtk.TextLayer(t.loc["one", "a"], "big\ntext", fontsize=30)
    assert not layer.get_in_layout()
    assert np.concatenate(_sizes(t, fig)) == pytest.approx(np.concatenate(expected))
    assert t.backend.cell(1, 1).get_text().get_visible()


def test_content_hides_the_cell_text_and_remove_shows_it(make):
    t, fig = make()
    layer = mtk.TextLayer(t.loc["one", "a"], "x", in_layout=True)
    text = t.backend.cell(1, 1).get_text()
    assert not text.get_visible()
    # the string stays readable
    assert t.loc["one", "a"].texts == ["1.5"]
    layer.remove()
    assert text.get_visible()
    assert t.backend.sizes.content == {}


def test_set_in_layout_false_shows_the_text_and_restores_the_zorder(make):
    t, fig = make()
    layer = mtk.TextLayer(t.loc["one", "a"], "x")
    assert layer.artist.get_zorder() == mtk.TEXT_ZORDER
    layer.set_in_layout(True)
    assert layer.artist.get_zorder() == mtk.CONTENT_ZORDER
    assert mtk.TABLE_ZORDER < mtk.CONTENT_ZORDER < mtk.SPAN_ZORDER
    layer.set_in_layout(False)
    assert layer.artist.get_zorder() == mtk.TEXT_ZORDER
    assert t.backend.cell(1, 1).get_text().get_visible()


def test_a_given_zorder_wins(make):
    t, fig = make()
    layer = mtk.TextLayer(t.loc["one", "a"], "x", zorder=5, in_layout=True)
    assert layer.artist.get_zorder() == 5


def test_text_stays_hidden_while_another_content_layer_covers_it(make):
    t, fig = make()
    first = mtk.TextLayer(t.loc["one", "a"], "x", in_layout=True)
    mtk.TextLayer(t.loc["one", :], "row", in_layout=True)
    first.remove()
    assert not t.backend.cell(1, 1).get_text().get_visible()


def test_set_text_on_a_content_cell_raises_and_changes_nothing(make):
    t, fig = make()
    mtk.TextLayer(t.loc["two", "a"], "x", in_layout=True)
    with pytest.raises(ValueError, match="content layer 'TextLayer' hides it"):
        t.loc[:, "a"].set(text="new")
    assert t.loc[:, "a"].texts == ["1.5", "2.0", "3.0"]
    with pytest.raises(ValueError, match="hides it"):
        t.loc[:, "a"].set(text=lambda v: f"{v}!")
    # other text properties still reach the hidden cell text
    t.loc["two", "a"].set(color="red")
    assert t.backend.cell(2, 1).get_text().get_color() == "red"


def test_set_text_error_names_the_layer_label(make):
    t, fig = make()
    t.loc[:, "a"].images({2.0: FLAG}, in_layout=True)
    with pytest.raises(ValueError, match=r"cell \(2, 1\): the content layer 'image'"):
        t.loc["two", "a"].set(text="x")
    # a cell without a content layer still takes a text
    t.loc["one", "a"].set(text="x")
    assert t.loc["one", "a"].texts == ["x"]


def test_hidden_text_does_not_shrink_the_auto_font_size(make):
    long = "a text far too long to fit an equal share of the box"
    t, fig = make(fontsize=None)
    t.loc["one", "a"].set(text=long)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() < 10
    mtk.TextLayer(t.loc["one", "a"], "short", in_layout=True)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() == 10


def test_images_in_layout_hides_only_cells_with_an_image(make):
    t, fig = make()
    t.loc[:, "a"].images({1.5: FLAG, 3.0: FLAG}, in_layout=True)
    group = t.layers["images"][0]
    assert group.get_in_layout()
    visible = [t.backend.cell(row, 1).get_text().get_visible() for row in (1, 2, 3)]
    assert visible == [False, True, False]
    group.set_in_layout(False)
    assert not group.get_in_layout()
    assert all(t.backend.cell(row, 1).get_text().get_visible() for row in (1, 2, 3))


def test_base_layer_needs_no_room(make):
    t, fig = make()
    expected = _sizes(t, fig)
    layer = mtk.Layer(t.loc["one", "a"], [], label="mine")
    layer.set_in_layout(True)
    assert np.concatenate(_sizes(t, fig)) == pytest.approx(np.concatenate(expected))
    with pytest.raises(ValueError, match="'mine'"):
        t.loc["one", "a"].set(text="x")


def test_plottable_refuses_content():
    plottable = pytest.importorskip("plottable")
    fig, ax = plt.subplots()
    wrapped = mtk.Table.wrap(plottable.Table(DATA, ax=ax))
    layer = mtk.TextLayer(wrapped.cells[1, 1], "x")
    with pytest.raises(NotImplementedError, match="keeps no row heights"):
        layer.set_in_layout(True)
    assert not layer.get_in_layout()
    plt.close(fig)
