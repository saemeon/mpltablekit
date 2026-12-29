"""Sizes in points at draw: row heights, column widths and pads laid out at each draw.

Figures are 4 x 3 in at 100 dpi with an axes that fills the figure. One point is
100 / 72 px. The base row height is 1.2 em of the table's base font size, an em
is that font size in points.
"""

import io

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


@pytest.fixture
def draw():
    figures = []

    def _draw(data=DATA, backend="matplotlib", **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        t = mtk.table(data, ax=ax, backend=backend, **kwargs)
        fig.canvas.draw()
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _lines(fig, x):
    """Return the y of each dark horizontal line in the pixel column `x`, from the top.

    A line is a run of dark pixels; its y is the darkness-weighted centre, so an
    antialiased line between two pixel rows counts once.
    """
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())[:, int(x), :3].mean(axis=1)
    dark = 255 - image
    ink = dark > 40
    centres, start = [], None
    for y, on in enumerate([*ink, False]):
        if on and start is None:
            start = y
        elif not on and start is not None:
            ys = np.arange(start, y)
            centres.append(float((ys * dark[start:y]).sum() / dark[start:y].sum()))
            start = None
    return centres


def _row_heights_px(fig, x):
    lines = _lines(fig, x)
    return np.diff(lines)


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer())


# rows keep points without a bbox (point 14)


def test_rows_are_1_2_em_and_keep_points_after_resize_and_axes_change(draw):
    t, fig, ax = draw(fontsize=11)
    row = 1.2 * 11 * PX  # 18.3 px
    x = _extent(t.backend.cell(1, 2), fig).x0 + 5
    np.testing.assert_allclose(_row_heights_px(fig, x), [row] * 4, atol=1)
    fig.set_size_inches(4, 1.5)
    x = _extent(t.backend.cell(1, 2), fig).x0 + 5
    np.testing.assert_allclose(_row_heights_px(fig, x), [row] * 4, atol=1)
    fig.set_size_inches(4, 3)
    ax.set_position((0, 0, 1, 1 / 3))
    x = _extent(t.backend.cell(1, 2), fig).x0 + 5
    np.testing.assert_allclose(_row_heights_px(fig, x), [row] * 4, atol=1)


def test_auto_font_size_rows_are_12_points(draw):
    t, fig, ax = draw()
    x = _extent(t.backend.cell(1, 2), fig).x0 + 5
    np.testing.assert_allclose(_row_heights_px(fig, x), [12 * PX] * 4, atol=1)
    ax.set_position((0, 0, 1, 0.5))
    x = _extent(t.backend.cell(1, 2), fig).x0 + 5
    np.testing.assert_allclose(_row_heights_px(fig, x), [12 * PX] * 4, atol=1)


def test_bbox_rows_fill_the_box_and_keep_their_ratios(draw):
    t, fig, ax = draw(fontsize=10, bbox=(0, 0, 1, 1))
    t.cells[0, :].set(height=2)
    x = 390
    # 4 rows, the first twice as high: 5 shares of the 300 px axes
    heights = _row_heights_px(fig, x)
    np.testing.assert_allclose(heights, [120, 60, 60, 60], atol=1.5)
    fig.set_size_inches(4, 1.5)
    heights = _row_heights_px(fig, x)
    np.testing.assert_allclose(heights, [60, 30, 30, 30], atol=1.5)


# column widths (points 1 and 2)


def test_label_column_fits_and_data_columns_share_the_rest(draw):
    t, fig, ax = draw(fontsize=10)
    label = _extent(t.backend.cell(1, 0), fig)
    text = t.backend.cell(3, 0).get_text()  # "three", the longest label
    need = _extent(text, fig).width + 10 * PX  # a pad of 0.5 em each side
    assert label.width == pytest.approx(need, abs=1)
    data = [_extent(t.backend.cell(1, c), fig).width for c in (1, 2)]
    assert data[0] == pytest.approx(data[1])
    assert label.width + sum(data) == pytest.approx(400, abs=0.5)
    fig.set_size_inches(3, 3)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 0), fig).width == pytest.approx(label.width)
    data = [_extent(t.backend.cell(1, c), fig).width for c in (1, 2)]
    assert label.width + sum(data) == pytest.approx(300, abs=0.5)


def test_label_column_shrinks_when_its_texts_get_shorter(draw):
    t, fig, ax = draw(fontsize=10)
    t.backend.cell(3, 0).get_text().set_text("a much longer label")
    fig.canvas.draw()
    long = _extent(t.backend.cell(1, 0), fig).width
    t.backend.cell(3, 0).get_text().set_text("x")
    fig.canvas.draw()
    short = _extent(t.backend.cell(1, 0), fig).width
    assert short < long / 2


def test_label_column_fits_under_the_auto_font_size(draw):
    t, fig, ax = draw()
    label = _extent(t.backend.cell(1, 0), fig).width
    data = _extent(t.backend.cell(1, 1), fig).width
    assert label < data  # "three" at 10 pt is narrower than a third of 400 px
    assert label + 2 * data == pytest.approx(400, abs=0.5)


def test_auto_font_size_grows_back_after_a_resize(draw):
    t, fig, ax = draw()
    size = t.backend.cell(1, 1).get_fontsize()
    fig.set_size_inches(0.6, 3)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() < size
    fig.set_size_inches(4, 3)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() == size


def test_set_width_in_em_stays_on_resize(draw):
    t, fig, ax = draw(fontsize=10)
    t.cells[:, 2].set(width=8)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 2), fig).width == pytest.approx(80 * PX)
    fig.set_size_inches(6, 2)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 2), fig).width == pytest.approx(80 * PX)
    label = _extent(t.backend.cell(1, 0), fig).width
    data = _extent(t.backend.cell(1, 1), fig).width
    assert label + data + 80 * PX == pytest.approx(600, abs=0.5)


def test_label_width_keyword_fixes_the_label_column(draw):
    t, fig, ax = draw(fontsize=10, label_width=6)
    assert _extent(t.backend.cell(2, 0), fig).width == pytest.approx(60 * PX)
    t.backend.cell(3, 0).get_text().set_text("a much longer label")
    fig.canvas.draw()
    assert _extent(t.backend.cell(2, 0), fig).width == pytest.approx(60 * PX)


def test_label_width_is_set_width_on_the_label_column(draw):
    by_keyword, fig1, _ = draw(fontsize=10, label_width=6)
    by_set, fig2, _ = draw(fontsize=10)
    by_set.cells[:, 0].set(width=6)
    fig2.canvas.draw()
    for row in range(4):
        a = _extent(by_keyword.backend.cell(row, 0), fig1)
        b = _extent(by_set.backend.cell(row, 0), fig2)
        np.testing.assert_allclose(a.bounds, b.bounds)


def test_fixed_font_data_column_never_narrower_than_its_texts(draw):
    data = pd.DataFrame({"a": ["a rather long text in a cell"]}, index=["x"])
    t, fig, ax = draw(data, fontsize=10)
    fig.set_size_inches(1.5, 3)
    fig.canvas.draw()
    cell = t.backend.cell(1, 1)
    need = _extent(cell.get_text(), fig).width / (1 - 2 * 0.1)
    assert _extent(cell, fig).width >= need - 0.5


# data columns from content: each gets its need, the rest share the free width

LONG = "a rather long text in this cell"
WIDE = pd.DataFrame({"long": [LONG], "short": ["ab"]}, index=["x"])


def _need(cell, fig):
    # matplotlib pads a data cell by 0.1 of its width on each side
    return _extent(cell.get_text(), fig).width / (1 - 2 * 0.1)


@pytest.mark.parametrize(
    ("needs", "free", "expected"),
    [
        # all fit an equal share of 150: each gets 50
        ({1: 50, 2: 10, 3: 10}, 150, {1: 50, 2: 50, 3: 50}),
        # column 1 needs 100 > 50: the other two share 50
        ({1: 100, 2: 10, 3: 10}, 150, {1: 100, 2: 25, 3: 25}),
        # 1 takes 100 of 160; then 40 > 60 / 2, so 2 takes 40 and 3 gets 20
        ({1: 100, 2: 40, 3: 10}, 160, {1: 100, 2: 40, 3: 20}),
    ],
)
def test_share_width_gives_each_column_its_need_then_shares(needs, free, expected):
    from mpltablekit import _sizes

    assert _sizes.share_width(needs, free) == pytest.approx(expected)


def test_wide_data_column_gets_its_need_and_the_rest_share_the_box(draw):
    # an equal share is (400 - label) / 2, under 190 px; the long text needs
    # about 215 px. Before, the long column took its need, the table grew past
    # its bbox and matplotlib shrank every column, so the long text overflowed.
    t, fig, ax = draw(WIDE, fontsize=10, bbox=(0, 0, 1, 1))
    label = _extent(t.backend.cell(1, 0), fig).width
    long = _extent(t.backend.cell(1, 1), fig).width
    short = _extent(t.backend.cell(1, 2), fig).width
    need = _need(t.backend.cell(1, 1), fig)
    assert need > (400 - label) / 2
    assert long == pytest.approx(need, abs=0.5)
    assert short == pytest.approx(400 - label - need, abs=0.5)


def test_data_columns_share_equally_when_their_texts_fit(draw):
    data = pd.DataFrame({"a": ["ab"], "b": ["abcd"], "c": ["a"]}, index=["x"])
    t, fig, ax = draw(data, fontsize=10, bbox=(0, 0, 1, 1))
    label = _extent(t.backend.cell(1, 0), fig).width
    widths = [_extent(t.backend.cell(1, c), fig).width for c in (1, 2, 3)]
    np.testing.assert_allclose(widths, [(400 - label) / 3] * 3, atol=0.5)


def test_set_width_wins_over_the_need_of_a_data_column(draw):
    t, fig, ax = draw(WIDE, fontsize=10, bbox=(0, 0, 1, 1))
    t.loc[:, ["long"]].set(width=5)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 1), fig).width == pytest.approx(50 * PX)
    label = _extent(t.backend.cell(1, 0), fig).width
    short = _extent(t.backend.cell(1, 2), fig).width
    assert short == pytest.approx(400 - label - 50 * PX, abs=0.5)


def test_overflow_warns_at_a_save_and_names_the_wide_columns():
    data = pd.DataFrame({"long": [LONG], "Long two": [LONG]}, index=["x"])
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtk.table(data, ax=ax, fontsize=10, bbox=(0, 0, 1, 1))
    # a layout without a draw (as for a tight layout) does not warn
    t.artist.get_window_extent(fig.canvas.get_renderer())
    with pytest.warns(UserWarning, match=r"does not fit .*'long', 'Long two'"):
        fig.savefig(io.BytesIO())
    plt.close(fig)


def _too_wide(layout=None):
    fig, ax = plt.subplots(figsize=(1.5, 3), layout=layout)
    ax.axis("off")
    data = pd.DataFrame({"a": ["a rather long text in a cell"]}, index=["x"])
    mtk.table(data, ax=ax, fontsize=10)
    return fig


def test_a_draw_that_only_measures_does_not_warn(recwarn):
    # a caller may draw to measure, then give the figure its size
    fig = _too_wide()
    fig.canvas.draw()
    fig.draw_without_rendering()
    fig.set_size_inches(6, 3)
    fig.savefig(io.BytesIO())
    plt.close(fig)
    assert not [w for w in recwarn if "does not fit its box" in str(w.message)]


# matplotlib's own warnings: the figure is too narrow for its layout engines
@pytest.mark.filterwarnings("ignore:constrained_layout not applied")
@pytest.mark.filterwarnings("ignore:Tight layout not applied")
@pytest.mark.parametrize("kind", ["png", "svg", "pdf"])
@pytest.mark.parametrize("layout", [None, "constrained", "tight"])
def test_saving_a_table_that_is_too_wide_warns(kind, layout):
    fig = _too_wide(layout)
    fig.canvas.draw()
    with pytest.warns(UserWarning, match="does not fit its box"):
        fig.savefig(io.BytesIO(), format=kind)
    plt.close(fig)


def test_a_draw_in_a_window_warns(monkeypatch):
    fig = _too_wide()
    # as a GUI back end's canvas: it names its event loop and has a window
    monkeypatch.setattr(
        type(fig.canvas), "required_interactive_framework", "qt", raising=False
    )
    with pytest.warns(UserWarning, match="does not fit its box"):
        fig.canvas.draw()
    plt.close(fig)


def test_no_overflow_warning_when_the_columns_fit(draw, recwarn):
    _, fig, _ = draw(WIDE, fontsize=10, bbox=(0, 0, 1, 1))
    fig.savefig(io.BytesIO())
    assert not [w for w in recwarn if "does not fit" in str(w.message)]


def test_auto_font_size_shares_equally_and_does_not_warn(draw, recwarn):
    t, fig, ax = draw(WIDE, bbox=(0, 0, 1, 1))
    label = _extent(t.backend.cell(1, 0), fig).width
    widths = [_extent(t.backend.cell(1, c), fig).width for c in (1, 2)]
    np.testing.assert_allclose(widths, [(400 - label) / 2] * 2, atol=0.5)
    assert t.backend.cell(1, 1).get_fontsize() < 10
    fig.savefig(io.BytesIO())
    assert not [w for w in recwarn if "does not fit" in str(w.message)]


# multi-line rows (point 9) and set heights


def _one_line_height(fig, fontsize):
    text = fig.text(0, 0, "x", fontsize=fontsize)
    height = _extent(text, fig).height
    text.remove()
    return height


def test_two_line_label_grows_its_row(draw):
    data = pd.DataFrame({"a": [1.0, 2.0]}, index=["one", "two\nlines"])
    t, fig, ax = draw(data, fontsize=10)
    text = t.backend.cell(2, 0).get_text()
    extra = _extent(text, fig).height - _one_line_height(fig, 10)
    assert extra == pytest.approx(1.2 * 10 * PX, rel=0.25)  # about one line spacing
    one = _extent(t.backend.cell(1, 1), fig).height
    two = _extent(t.backend.cell(2, 1), fig).height
    assert one == pytest.approx(12 * PX)
    assert two == pytest.approx(12 * PX + extra, abs=0.5)


def test_set_height_is_a_minimum(draw):
    data = pd.DataFrame({"a": [1.0, 2.0]}, index=["one", "two\nlines"])
    t, fig, ax = draw(data, fontsize=10)
    natural = _extent(t.backend.cell(2, 1), fig).height
    t.cells[2, :].set(height=1.2)
    fig.canvas.draw()
    assert _extent(t.backend.cell(2, 1), fig).height == pytest.approx(natural)
    t.cells[2, :].set(height=3)
    fig.canvas.draw()
    assert _extent(t.backend.cell(2, 1), fig).height == pytest.approx(36 * PX)


def test_set_height_after_align_below_uses_the_base_row_height():
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(4, 4), dpi=100)
    top.bar(["a", "b"], [1, 2])
    bottom.axis("off")
    data = pd.DataFrame([[1.0, 2.0]], index=["r"], columns=["a", "b"])
    t = mtk.table(data, ax=bottom, fontsize=10)
    t.align_below(top)
    fig.canvas.draw()
    t.cells[0, :].set(height=1.4)
    fig.canvas.draw()
    header = _extent(t.backend.cell(0, 1), fig).height
    body = _extent(t.backend.cell(1, 1), fig).height
    assert body == pytest.approx(12 * PX)
    assert header == pytest.approx(1.4 * 12 * PX)
    fig.set_size_inches(4, 2)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 1), fig).height == pytest.approx(12 * PX)
    plt.close(fig)


# pads in em


def test_cell_pad_in_em(draw):
    t, fig, ax = draw(fontsize=10)
    cell = t.backend.cell(1, 1)
    cell.get_text().set_horizontalalignment("left")
    t.cells[1, 1].set(pad=1)
    fig.canvas.draw()
    assert _extent(cell.get_text(), fig).x0 == pytest.approx(
        _extent(cell, fig).x0 + 10 * PX, abs=1
    )


def test_title_text_pad_is_the_cell_pad_not_a_fraction_of_the_span(draw):
    # "P" has no row of its own, so a title row "P" stands before a and b
    index = pd.MultiIndex.from_tuples([("P", "a"), ("P", "b")])
    data = pd.DataFrame({"v": [1.0, 2.0]}, index=index)
    t, fig, ax = draw(data, fontsize=10, rows=mtk.indented_rows)
    t.titles.set(ha="left", pad=0.5)
    fig.canvas.draw()
    (title,) = [a for a in ax.get_children() if a.get_gid() == "mtk-title-text"]
    left = _extent(t.backend.cell(1, 0), fig).x0
    assert _extent(title, fig).x0 == pytest.approx(left + 5 * PX, abs=1)


def test_default_title_pad_is_the_first_cells_pad(draw):
    # "P" has no row of its own, so a title row "P" stands before a and b
    index = pd.MultiIndex.from_tuples([("P", "a"), ("P", "b")])
    data = pd.DataFrame({"v": [1.0, 2.0]}, index=index)
    t, fig, ax = draw(data, fontsize=10, rows=mtk.indented_rows)
    t.titles.set(ha="left")
    fig.canvas.draw()
    (title,) = [a for a in ax.get_children() if a.get_gid() == "mtk-title-text"]
    first = _extent(t.backend.cell(1, 0), fig)
    # the label pad, 0.5 em of 10 pt
    assert _extent(title, fig).x0 == pytest.approx(first.x0 + 5 * PX, abs=1)


# other back ends


def test_blume_rows_keep_points_after_an_axes_change(draw):
    pytest.importorskip("blume")
    t, fig, ax = draw(fontsize=10, backend="blume")
    assert _extent(t.backend.cell(1, 1), fig).height == pytest.approx(12 * PX)
    ax.set_position((0, 0, 1, 0.5))
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 1), fig).height == pytest.approx(12 * PX)
    t.cells[:, 2].set(width=8)
    fig.canvas.draw()
    assert _extent(t.backend.cell(1, 2), fig).width == pytest.approx(80 * PX)


def test_plottable_refuses_width():
    plottable = pytest.importorskip("plottable")
    fig, ax = plt.subplots()
    wrapped = mtk.Table.wrap(plottable.Table(DATA, ax=ax))
    with pytest.raises(NotImplementedError, match="plottable"):
        wrapped.cells[1, 1].set(width=5)
    plt.close(fig)


# the size record


def test_size_record_holds_the_drawn_sizes_and_box():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0.25, 0.5, 0.5, 0.25))  # 200 x 75 px from (100, 150)
    ax.axis("off")
    t = mtk.table(DATA, ax=ax, fontsize=10, bbox=(0, 0, 1, 1), rows=mtk.indented_rows)
    fig.canvas.draw()
    record = t._sizes
    assert record is t.backend.sizes
    assert record.fontsize == 10
    assert record.indent == 1.0
    # 4 rows over 75 px and 2 columns of a 200 px box, in points
    np.testing.assert_allclose(record.rows_pt, [75 / 4 * 72 / 100] * 4)
    assert sum(record.cols_pt) == pytest.approx(200 * 72 / 100)
    np.testing.assert_allclose(record.box, (0.25, 0.5, 0.75, 0.75))
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    np.testing.assert_allclose(record.rows_pt, [150 / 4 * 72 / 100] * 4)
    np.testing.assert_allclose(record.box, (0.25, 0.5, 0.75, 0.75))
    plt.close(fig)


# default pad of label cells


@pytest.mark.parametrize("label", ["x", "Vienna"])
def test_fitted_label_column_is_its_text_plus_1_em(draw, label):
    data = pd.DataFrame({"a": [1.0]}, index=[label])
    t, fig, ax = draw(data, fontsize=10)
    text = _extent(t.backend.cell(1, 0).get_text(), fig).width
    # 0.5 em each side: 10 pt = 13.9 px at 100 dpi
    assert _extent(t.backend.cell(1, 0), fig).width == pytest.approx(
        text + 10 * PX, abs=0.5
    )


def test_label_text_sits_half_an_em_from_the_cell_edge(draw):
    data = pd.DataFrame({"a": [1.0]}, index=["x"])
    t, fig, ax = draw(data, fontsize=10)
    cell = t.backend.cell(1, 0)
    cell.get_text().set_horizontalalignment("left")
    fig.canvas.draw()
    assert _extent(cell.get_text(), fig).x0 == pytest.approx(
        _extent(cell, fig).x0 + 5 * PX, abs=1
    )


def test_set_pad_overrides_the_label_pad(draw):
    data = pd.DataFrame({"a": [1.0]}, index=["Vienna"])
    t, fig, ax = draw(data, fontsize=10)
    t.cells[:, 0].set(pad=1)
    fig.canvas.draw()
    text = _extent(t.backend.cell(1, 0).get_text(), fig).width
    assert _extent(t.backend.cell(1, 0), fig).width == pytest.approx(
        text + 20 * PX, abs=0.5
    )


def test_auto_font_size_keeps_the_base_size_with_a_pad_in_em(draw):
    # the required width of a cell with a pad in em was in pixels, its width in
    # axes fractions, so the auto font size shrank to 1 pt
    t, fig, ax = draw()
    t.cells[:, 1].set(pad=0.5)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() == 10


def test_blume_label_keeps_blumes_own_pad(draw):
    pytest.importorskip("blume")
    data = pd.DataFrame({"a": [1.0]}, index=["x"])
    t, fig, ax = draw(data, fontsize=10, backend="blume")
    text = _extent(t.backend.cell(1, 0).get_text(), fig).width
    # blume pads each side by 0.7 times the font size, taken as pixels: 7 px
    assert _extent(t.backend.cell(1, 0), fig).width == pytest.approx(
        text + 2 * 0.7 * 10, abs=0.5
    )


@pytest.mark.parametrize("n", range(1, 25))
def test_a_fitted_label_column_does_not_shrink_the_automatic_font(n):
    # the column is exactly as wide as its longest label; rounding in the unit
    # change made some labels "too wide" by 1e-17, and the font shrank to 9 pt
    data = pd.DataFrame({"a": [1]}, index=["three words here for it"[:n]])
    fig = plt.figure(figsize=(6, 4), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtk.table(data, ax=ax)
    fig.canvas.draw()
    size = t.backend.cell(1, 0).get_fontsize()
    plt.close(fig)
    assert size == 10
