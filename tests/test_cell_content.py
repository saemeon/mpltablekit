"""CellContent: offsetbox content in cells, which makes room and follows the font.

Figures are 4 x 3 in at 100 dpi with an axes that fills the figure. One point is
100 / 72 px. The base row height is 1.2 em; an em is the table's font size.
Expected sizes come from offsetboxes measured on their own, not through a table.
"""

import warnings

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.offsetbox import HPacker, OffsetImage, TextArea, VPacker

import mpltablelayers as mtl

matplotlib.use("Agg")

PX = 100 / 72  # pixels per point at 100 dpi
DATA = pd.DataFrame(
    {"a": [1.5, 2.0, 3.0], "b": [4.0, 5.0, 6.0]}, index=["one", "two", "three"]
)


@pytest.fixture
def make():
    figures = []

    def _make(data=DATA, backend="matplotlib", **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        kwargs.setdefault("fontsize", 10)
        t = mtl.table(data, ax=ax, backend=backend, **kwargs)
        figures.append(fig)
        return t, fig

    yield _make
    for fig in figures:
        plt.close(fig)


def _sizes(t, fig):
    fig.canvas.draw()
    sizes = t.backend.sizes
    return list(sizes.rows_px), list(sizes.cols_px)


def _measure(box):
    """Return the width and height of an offsetbox in its own figure, in pixels."""
    fig = plt.figure(dpi=100)
    box.set_figure(fig)
    renderer = fig.canvas.get_renderer()
    bbox = box.get_bbox(renderer)
    plt.close(fig)
    return bbox.width, bbox.height


def _value_over_delta(size=8):
    return VPacker(
        children=[
            TextArea("12.3"),
            TextArea("+0.4", textprops={"color": "0.5", "size": size}),
        ],
        align="right",
    )


def _line_height(size):
    """Return the height of a TextArea of one line at `size` points, in pixels."""
    return _measure(TextArea("lp", textprops={"size": size}))[1]


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
def test_row_grows_to_the_content_height(make, backend):
    pytest.importorskip(backend)
    t, fig = make(backend=backend)
    mtl.CellContent(t.loc["two", "a"], _value_over_delta())
    rows, _ = _sizes(t, fig)
    _, height = _measure(_value_over_delta())
    # the box plus the space a one-line text has in a 1.2 em row
    expected = height + 1.2 * 10 * PX - _line_height(10)
    assert height > 1.2 * 10 * PX
    assert rows[2] == pytest.approx(expected)
    # the other rows keep the base height
    assert rows[1] == pytest.approx(1.2 * 10 * PX)


def test_one_text_line_needs_the_base_row_height(make):
    t, fig = make()
    mtl.CellContent(t.loc["two", "a"], TextArea("2.0"))
    rows, _ = _sizes(t, fig)
    assert rows[2] == pytest.approx(1.2 * 10 * PX)


def test_label_column_fits_icon_plus_text(make):
    u, fig = make()
    _, plain = _sizes(u, fig)
    t, fig = make()

    def pair():
        return HPacker(children=[TextArea("●"), TextArea("three")], sep=3)

    mtl.CellContent(t.labels["three"], pair())
    _, cols = _sizes(t, fig)
    # the plain column fits its widest label, "three", plus the label padding;
    # the pair is wider by the icon and the gap
    text_width, _ = _measure(TextArea("three"))
    pair_width, _ = _measure(pair())
    icon_width, _ = _measure(TextArea("●"))
    assert pair_width == pytest.approx(icon_width + 3 * PX + text_width)
    assert cols[0] == pytest.approx(plain[0] - text_width + pair_width)


def test_content_follows_a_changed_cell_font_size(make):
    t, fig = make()
    t.loc["two", "a"].set(fontsize=20)
    box = _value_over_delta()
    layer = mtl.CellContent(t.loc["two", "a"], box)
    rows, _ = _sizes(t, fig)
    top, bottom = (area.get_children()[0] for area in box.get_children())
    # sizes are read at the default 10 pt and scale with the 20 pt cell font
    assert top.get_fontsize() == pytest.approx(20)
    assert bottom.get_fontsize() == pytest.approx(16)
    # the same box written at 20 and 16 pt, measured on its own
    big = VPacker(
        children=[
            TextArea("12.3", textprops={"size": 20}),
            TextArea("+0.4", textprops={"color": "0.5", "size": 16}),
        ],
        align="right",
    )
    _, height = _measure(big)
    assert rows[2] == pytest.approx(height + 1.2 * 20 * PX - _line_height(20))
    assert layer.get_in_layout()


def test_packer_pad_and_sep_scale_with_the_font(make):
    t, fig = make()
    t.loc["two", "a"].set(fontsize=20)
    box = HPacker(children=[TextArea("x"), TextArea("y")], sep=3, pad=1)
    mtl.CellContent(t.loc["two", "a"], box)
    fig.canvas.draw()
    assert box.sep == pytest.approx(6)
    assert box.pad == pytest.approx(2)


def test_a_given_fontsize_fixes_the_texts(make):
    t, fig = make(fontsize=None)
    box = _value_over_delta()
    mtl.CellContent(t.loc["two", "a"], box, fontsize=12)
    fig.canvas.draw()
    top, bottom = (area.get_children()[0] for area in box.get_children())
    assert top.get_fontsize() == pytest.approx(12)
    assert bottom.get_fontsize() == pytest.approx(9.6)


def test_auto_font_size_shrinks_wide_content(make):
    long = "a text far too long to fit an equal share of the box"
    t, fig = make(fontsize=None)
    t.loc["one", "a"].set(text=long)
    fig.canvas.draw()
    expected = t.backend.cell(1, 1).get_fontsize()
    assert expected < 10

    u, fig = make(fontsize=None)
    box = HPacker(children=[TextArea(long)])
    mtl.CellContent(u.loc["one", "a"], box)
    fig.canvas.draw()
    cell = u.backend.cell(1, 1)
    # the content counts as the text would: the same font size, and it fits
    assert cell.get_fontsize() == expected
    assert box.get_children()[0].get_children()[0].get_fontsize() == expected
    renderer = fig.canvas.get_renderer()
    assert box.get_bbox(renderer).width < cell.get_window_extent(renderer).width


def test_short_content_keeps_the_auto_font_size(make):
    t, fig = make(fontsize=None)
    mtl.CellContent(t.loc["one", "a"], TextArea("1.5"))
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() == 10


def test_content_draws_where_the_cell_text_would(make):
    t, fig = make()
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    text = t.backend.cell(2, 1).get_text()
    expected = text.get_window_extent(renderer)
    u, fig = make()
    layer = mtl.CellContent(u.loc["two", "a"], TextArea("2.0"))
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    drawn = layer.artist.get_window_extent(renderer)
    # right-aligned at the padded right edge, as the number it replaces
    assert drawn.x1 == pytest.approx(expected.x1, abs=0.5)
    assert drawn.width == pytest.approx(expected.width, abs=0.5)


def test_content_follows_the_cell_alignment(make):
    t, fig = make()
    layer = mtl.CellContent(t.loc["two", "a"], TextArea("2.0"))
    t.loc["two", "a"].set(ha="left")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    cell = t.backend.cell(2, 1).get_window_extent(renderer)
    drawn = layer.artist.get_window_extent(renderer)
    assert drawn.x0 - cell.x0 < cell.x1 - drawn.x1


def test_cell_text_is_hidden_and_set_text_raises(make):
    t, fig = make()
    layer = mtl.CellContent(t.loc["two", "a"], TextArea("x"))
    text = t.backend.cell(2, 1).get_text()
    assert not text.get_visible()
    assert layer.artist.get_zorder() == mtl.CONTENT_ZORDER
    with pytest.raises(ValueError, match="content layer 'cell_content' hides it"):
        t.loc["two", "a"].set(text="new")
    assert t.loc["two", "a"].texts == ["2.0"]
    layer.remove()
    assert text.get_visible()


def test_out_of_the_layout_changes_no_size(make):
    t, fig = make()
    expected = _sizes(t, fig)
    layer = mtl.CellContent(t.loc["two", "a"], _value_over_delta(), in_layout=False)
    assert not layer.get_in_layout()
    assert _sizes(t, fig) == pytest.approx(expected)
    assert t.backend.cell(2, 1).get_text().get_visible()


def test_image_beside_text(make):
    t, fig = make()
    image = np.zeros((20, 30, 3))

    def pair():
        return HPacker(children=[OffsetImage(image), TextArea("2.0")], sep=3)

    mtl.CellContent(t.loc["two", "a"], pair())
    rows, cols = _sizes(t, fig)
    width, height = _measure(pair())
    # OffsetImage draws one image pixel per point: 20 pt high
    assert height >= 20 * PX
    assert rows[2] == pytest.approx(height + 1.2 * 10 * PX - _line_height(10))


def _wide_data():
    # one long number, so column "a" is as wide as its text needs
    data = pd.DataFrame(
        np.ones((3, 6)), columns=list("abcdef"), index=["one", "two", "three"]
    )
    data["a"] = [12345678.5, -22345678.5, 0.0]
    return data


@pytest.mark.parametrize("verb", ["icons", "delta_arrows"])
def test_icons_in_layout_make_room(make, verb):
    data = _wide_data()
    u, fig = make(data=data)
    _, plain = _sizes(u, fig)
    t, fig = make(data=data)
    sel = t.loc[:, ["a"]]
    if verb == "icons":
        sel.icons([0], ["▼", "▲"], in_layout=True)
    else:
        sel.delta_arrows(in_layout=True)
    _, cols = _sizes(t, fig)
    # the widest cell, "-22345678.5", gets a down arrow. A matplotlib cell pads
    # its text by Cell.PAD (0.1) of the cell width on each side: width / 0.8.
    icon_width, _ = _measure(TextArea("▼"))
    assert cols[1] == pytest.approx(plain[1] + (icon_width + 3 * PX) / 0.8)
    group = t.layers[verb][0]
    assert all(isinstance(layer, mtl.CellContent) for layer in group)
    # the copy of the cell text is in the box, the cell text is hidden
    first = group[0]
    texts = [area.get_text() for area in first.box.get_children()]
    assert texts == ["▲", "12345678.5"]
    assert not t.backend.cell(1, 1).get_text().get_visible()


def test_delta_arrows_in_layout_skip_zero(make):
    t, fig = make(data=_wide_data())
    t.loc[:, ["a"]].delta_arrows(in_layout=True)
    assert len(t.layers["delta_arrows"][0]) == 2
    assert t.backend.cell(3, 1).get_text().get_visible()


def test_icon_on_the_right_follows_the_text(make):
    t, fig = make(data=_wide_data())
    t.loc[:, ["a"]].delta_arrows(loc="right", in_layout=True)
    box = t.layers["delta_arrows"][0][0].box
    assert [area.get_text() for area in box.get_children()] == ["12345678.5", "▲"]


@pytest.mark.parametrize("verb", ["icons", "delta_arrows"])
def test_icons_by_default_change_no_size(make, verb):
    data = _wide_data()
    u, fig = make(data=data)
    expected = _sizes(u, fig)
    t, fig = make(data=data)
    sel = t.loc[:, ["a"]]
    if verb == "icons":
        sel.icons([0], ["▼", "▲"])
    else:
        sel.delta_arrows()
    assert _sizes(t, fig) == pytest.approx(expected)
    group = t.layers[verb][0]
    assert all(type(layer) is mtl.TextLayer for layer in group)
    assert t.backend.cell(1, 1).get_text().get_visible()


def test_icons_in_layout_on_blume(make):
    pytest.importorskip("blume")
    data = _wide_data()
    t, fig = make(data=data, backend="blume")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t.loc[:, ["a"]].delta_arrows(in_layout=True)
        fig.canvas.draw()
    assert not t.backend.cell(1, 1).get_text().get_visible()
    layers = list(t.layers["delta_arrows"][0])
    assert all(isinstance(layer, mtl.CellContent) for layer in layers)
    renderer = fig.canvas.get_renderer()
    widest = max(layer.get_required_width(renderer) for layer in layers)
    assert t.backend.sizes.cols_px[1] >= widest


def test_plottable_refuses_cell_content():
    plottable = pytest.importorskip("plottable")
    fig, ax = plt.subplots()
    wrapped = mtl.Table.wrap(plottable.Table(DATA, ax=ax))
    with pytest.raises(NotImplementedError, match="keeps no row heights"):
        mtl.CellContent(wrapped.cells[1, 1], TextArea("x"))
    # the refused layer is not left half made
    assert len(wrapped.layers) == 0
    # outside the layout, the box draws as decoration
    layer = mtl.CellContent(wrapped.cells[1, 1], TextArea("x"), in_layout=False)
    fig.canvas.draw()
    assert not layer.get_in_layout()
    plt.close(fig)
