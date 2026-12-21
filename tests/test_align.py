"""Tests for align_below and align_beside: drawn bounds against hand-computed pixels."""

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.transforms import Bbox

import mpltablekit as mtk

matplotlib.use("Agg")

DPI = 100
# Figure 6 x 4 in; the axes spans x 150-450 px and y 200-360 px.
AX_RECT = (0.25, 0.5, 0.5, 0.4)
ROW_PX = 25  # 0.25 in
PAD_PT = 10
PAD_PX = PAD_PT * DPI / 72


def _figure():
    fig = plt.figure(figsize=(6, 4), dpi=DPI)
    ax = fig.add_axes(AX_RECT)
    # without tick labels the axis has no tight box, so the spine is the edge
    ax.tick_params(labelbottom=False, labelleft=False)
    return fig, ax


def _table(ax, data, widths_px):
    """Draw `data` in `ax` with rows of ROW_PX and columns of the given widths."""
    t = mtk.table(data, ax=ax, fontsize=8)
    # at 8 pt and 100 dpi, one em is 100 / 9 px and the base row 1.2 em
    em = 8 / 72 * DPI
    t.cells[:, :].set(height=ROW_PX / (1.2 * em))
    for col, width in enumerate(widths_px):
        t.cells[:, col].set(width=width / em)
    return t


def _bounds(t, row, col):
    extent = t.cells[row, col].get_window_extent()
    return extent.x0, extent.y0, extent.x1, extent.y1


def _check(t, expected):
    for (row, col), box in expected.items():
        np.testing.assert_allclose(_bounds(t, row, col), box, atol=1e-6)


@pytest.fixture
def below():
    fig, ax = _figure()
    ax.set_xlim(0, 4)
    data = pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=["x", "y"])
    # label column 50 px; data column widths do not matter
    t = _table(ax, data, [50, 10, 10])
    mtk.align_below(t, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def _below_expected(x0, x1, xlim, y0):
    """Cells of the 3 x 3 table below an axes spanning x0-x1 px, bottom at y0."""
    scale = (x1 - x0) / (xlim[1] - xlim[0])
    edges = [x0 + (e - xlim[0]) * scale for e in (1, 2, 4)]
    cols = [(edges[0] - 50, edges[0]), (edges[0], edges[1]), (edges[1], edges[2])]
    top = y0 - PAD_PX
    rows = [(top - (r + 1) * ROW_PX, top - r * ROW_PX) for r in range(3)]
    expected = {
        (r, c): (cols[c][0], rows[r][0], cols[c][1], rows[r][1])
        for r in range(3)
        for c in range(3)
    }
    return expected


def test_below_places_columns_on_edges(below):
    t, _, _ = below
    _check(t, _below_expected(150, 450, (0, 4), 200))


def test_below_follows_resize(below):
    t, fig, _ = below
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    # axes: x 200-600 px, y 300-540 px; rows keep 25 px
    _check(t, _below_expected(200, 600, (0, 4), 300))


def test_below_follows_xlim(below):
    t, fig, ax = below
    ax.set_xlim(0, 8)
    fig.canvas.draw()
    _check(t, _below_expected(150, 450, (0, 8), 200))


def test_below_selection_transform_follows(below):
    t, fig, ax = below
    # made before the change, so the draw must update it
    transform = t.loc["y", "b"].transform
    ax.set_xlim(-1, 4)
    fig.canvas.draw()
    # the anchor of a selection is updated in the same layout, not one later
    corners = transform.transform([[0, 0], [1, 1]])
    box = _below_expected(150, 450, (-1, 4), 200)[(2, 2)]
    np.testing.assert_allclose(corners.ravel(), box, atol=1e-6)


def test_below_with_dates():
    fig, ax = _figure()
    months = pd.date_range("2025-01-01", periods=4, freq="MS")
    ax.plot(months, [1, 3, 2, 4])
    ax.set_xlim(months[0], months[-1])
    data = pd.DataFrame([[1, 2, 3]], columns=["Jan", "Feb", "Mar"], index=["v"])
    t = _table(ax, data, [50, 10, 10, 10])
    mtk.align_below(t, ax, col_edges=months, pad=PAD_PT)
    fig.canvas.draw()
    days = mdates.date2num(months)
    scale = 300 / (days[-1] - days[0])
    x = [150 + (d - days[0]) * scale for d in days]
    for col in range(3):
        x0, _, x1, _ = _bounds(t, 1, col + 1)
        np.testing.assert_allclose((x0, x1), (x[col], x[col + 1]), atol=1e-6)
    plt.close(fig)


def test_below_default_edges_centre_columns_on_positions():
    fig, ax = _figure()
    ax.bar(["p", "q"], [1, 2])
    ax.set_xlim(-0.5, 1.5)
    t = _table(ax, pd.DataFrame({"p": [1], "q": [2]}), [50, 10, 10])
    mtk.align_below(t, ax)
    fig.canvas.draw()
    # two units over 300 px: column p is 150-300 px, q 300-450 px
    np.testing.assert_allclose(_bounds(t, 1, 1)[::2], (150, 300), atol=1e-6)
    np.testing.assert_allclose(_bounds(t, 1, 2)[::2], (300, 450), atol=1e-6)
    plt.close(fig)


def test_below_wrong_number_of_edges():
    fig, ax = _figure()
    t = _table(ax, pd.DataFrame({"a": [1], "b": [2]}), [50, 10, 10])
    mtk.align_below(t, ax, col_edges=[0, 1])
    with pytest.raises(ValueError, match="give 3"):
        fig.canvas.draw()
    plt.close(fig)


@pytest.fixture
def beside():
    fig, ax = _figure()
    ax.set_ylim(-1, 2)
    data = pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=["x", "y"])
    t = _table(ax, data, [50, 60, 60])
    mtk.align_beside(t, ax, row_centers=[0, 1], pad=PAD_PT)
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def _beside_expected(x0, y0, y1, ylim, side="left", x1=None):
    """Cells of the 3 x 3 table beside an axes, rows centred on y = 0 and 1."""
    scale = (y1 - y0) / (ylim[1] - ylim[0])
    centres = [y0 + (c - ylim[0]) * scale for c in (0, 1)]
    body = [(c - ROW_PX / 2, c + ROW_PX / 2) for c in centres]
    top = max(body[0][1], body[1][1])
    rows = [(top, top + ROW_PX), body[0], body[1]]
    left = x0 - PAD_PX - 170 if side == "left" else x1 + PAD_PX
    bounds = np.cumsum([left, 50, 60, 60])
    expected = {
        (r, c): (bounds[c], rows[r][0], bounds[c + 1], rows[r][1])
        for r in range(3)
        for c in range(3)
    }
    return expected


def test_beside_places_rows_on_centres(beside):
    t, _, _ = beside
    _check(t, _beside_expected(150, 200, 360, (-1, 2)))


def test_beside_follows_resize(beside):
    t, fig, _ = beside
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    # axes: x 200-600 px, y 300-540 px; rows keep 25 px, columns their widths
    _check(t, _beside_expected(200, 300, 540, (-1, 2)))


def test_beside_follows_ylim(beside):
    t, fig, ax = beside
    ax.set_ylim(-2, 3)
    fig.canvas.draw()
    _check(t, _beside_expected(150, 200, 360, (-2, 3)))


def test_beside_on_the_right_with_category_centres():
    fig, ax = _figure()
    ax.barh(["x", "y"], [1, 2])
    ax.set_ylim(-1, 2)
    data = pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=["x", "y"])
    t = _table(ax, data, [50, 60, 60])
    mtk.align_beside(t, ax, row_centers=["x", "y"], side="right", pad=PAD_PT)
    fig.canvas.draw()
    _check(t, _beside_expected(150, 200, 360, (-1, 2), side="right", x1=450))
    plt.close(fig)


def test_beside_title_row_sits_above_its_row():
    fig, ax = _figure()
    ax.set_ylim(-1, 2)
    ax.invert_yaxis()
    index = pd.MultiIndex.from_tuples([("G", "x"), ("G", "y")])
    data = pd.DataFrame({"a": [1, 2]}, index=index)
    t = mtk.table(data, ax=ax, fontsize=8, rows=mtk.title_rows)
    assert [track.region.value for track in t.spec.drawn_rows] == [
        "header",
        "title",
        "body",
        "body",
    ]
    t.cells[:, :].set(height=ROW_PX / (1.2 * 8 / 72 * DPI))
    mtk.align_beside(t, ax, row_centers=[0, 1], pad=PAD_PT)
    fig.canvas.draw()
    # inverted y: y = 0 is at 360 - 160 / 3 px, y = 1 at 360 - 320 / 3 px
    centre_x = 360 - 160 / 3
    row_x = (centre_x - ROW_PX / 2, centre_x + ROW_PX / 2)
    expected = {
        2: row_x,  # data row x
        1: (row_x[1], row_x[1] + ROW_PX),  # title row above x
        0: (row_x[1] + ROW_PX, row_x[1] + 2 * ROW_PX),  # header above the title
    }
    for row, (y0, y1) in expected.items():
        _, b, _, top = _bounds(t, row, 1)
        np.testing.assert_allclose((b, top), (y0, y1), atol=1e-6)
    _, b, _, top = _bounds(t, 3, 1)
    centre_y = 360 - 320 / 3
    np.testing.assert_allclose((b + top) / 2, centre_y, atol=1e-6)
    plt.close(fig)


def test_later_call_replaces_earlier(below):
    t, fig, ax = below
    mtk.align_below(t, ax, col_edges=[0, 1, 2], pad=PAD_PT)
    fig.canvas.draw()
    x0, _, x1, _ = _bounds(t, 1, 2)
    np.testing.assert_allclose((x0, x1), (225, 300), atol=1e-6)


def test_replaced_call_no_longer_runs():
    fig, ax = _figure()
    ax.set_xlim(0, 4)
    t = _table(ax, pd.DataFrame({"a": [1], "b": [2]}), [50, 10, 10])
    # two edges for two columns would raise at the layout, were it still run
    mtk.align_below(t, ax, col_edges=[0, 1], pad=PAD_PT)
    mtk.align_below(t, ax, col_edges=[0, 1, 2], pad=PAD_PT)
    fig.canvas.draw()
    x0, _, x1, _ = _bounds(t, 1, 2)
    np.testing.assert_allclose((x0, x1), (225, 300), atol=1e-6)
    plt.close(fig)


def test_beside_rejects_unknown_side():
    fig, ax = _figure()
    t = _table(ax, pd.DataFrame({"a": [1]}), [50, 60])
    with pytest.raises(ValueError, match="side"):
        mtk.align_beside(t, ax, side="top")
    plt.close(fig)


def test_auto_width_label_column_follows_its_text():
    fig, ax = _figure()
    ax.set_xlim(0, 4)
    data = pd.DataFrame({"a": [1]}, index=["a long row label"])
    t = _table(ax, data, [50, 10])
    t.artist.auto_set_column_width([0])
    mtk.align_below(t, ax, col_edges=[1, 2], pad=PAD_PT)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    text = t.artist[1, 0].get_text().get_window_extent(renderer)
    x0, _, x1, _ = _bounds(t, 1, 0)
    # the text width plus a label pad of 0.5 em each side: 1 em of 8 pt is 100 / 9 px
    np.testing.assert_allclose(x1, 225, atol=1e-6)
    np.testing.assert_allclose(x1 - x0, text.width + 8 / 72 * DPI, rtol=1e-6)
    plt.close(fig)


LONG_LABELS = ["a long tick label", "another one", "the third long label"]


def _ticked_figure():
    """Return a figure whose axes has long, rotated tick labels on both axes."""
    fig = plt.figure(figsize=(6, 4), dpi=DPI)
    ax = fig.add_axes(AX_RECT)
    ax.set_xlim(0, 4)
    ax.set_ylim(-1, 2)
    ax.set_xticks([1, 2, 3], LONG_LABELS, rotation=60)
    ax.set_yticks([-0.5, 0.5, 1.5], LONG_LABELS, rotation=10)
    return fig, ax


def _cells_box(t):
    boxes = [cell.get_window_extent() for cell in t.artist.get_celld().values()]
    return Bbox.union(boxes)


def _below_check(t, fig, ax):
    fig.canvas.draw()
    tight = ax.xaxis.get_tightbbox()
    assert tight.y0 < ax.bbox.y0 - 20  # the labels reach well below the spine
    np.testing.assert_allclose(_cells_box(t).y1, tight.y0 - PAD_PX, atol=1e-6)


def test_below_sits_under_long_tick_labels():
    fig, ax = _ticked_figure()
    t = _table(ax, pd.DataFrame({"a": [1], "b": [2]}), [50, 10, 10])
    mtk.align_below(t, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    _below_check(t, fig, ax)
    fig.set_size_inches(8, 6)
    _below_check(t, fig, ax)
    # longer labels set after the call move the table down at the next draw
    ax.set_xticks([1, 2, 3], [label * 2 for label in LONG_LABELS], rotation=80)
    ax.set_xlabel("x label")
    _below_check(t, fig, ax)
    plt.close(fig)


def test_beside_sits_left_of_long_tick_labels():
    fig, ax = _ticked_figure()
    t = _table(ax, pd.DataFrame({"a": [1, 2]}), [50, 60])
    mtk.align_beside(t, ax, row_centers=[0, 1], pad=PAD_PT)
    for size in [(6, 4), (8, 6)]:
        fig.set_size_inches(*size)
        fig.canvas.draw()
        tight = ax.yaxis.get_tightbbox()
        assert tight.x0 < ax.bbox.x0 - 20
        np.testing.assert_allclose(_cells_box(t).x1, tight.x0 - PAD_PX, atol=1e-6)
    plt.close(fig)


def test_beside_on_the_right_skips_labels_on_the_left():
    fig, ax = _ticked_figure()
    t = _table(ax, pd.DataFrame({"a": [1, 2]}), [50, 60])
    mtk.align_beside(t, ax, row_centers=[0, 1], side="right", pad=PAD_PT)
    fig.canvas.draw()
    # the labels are on the left: the right spine is the edge
    np.testing.assert_allclose(_cells_box(t).x0, ax.bbox.x1 + PAD_PX, atol=1e-6)
    ax.yaxis.tick_right()
    fig.canvas.draw()
    tight = ax.yaxis.get_tightbbox()
    assert tight.x1 > ax.bbox.x1 + 20
    np.testing.assert_allclose(_cells_box(t).x0, tight.x1 + PAD_PX, atol=1e-6)
    plt.close(fig)


def _rows_of(image, rgb):
    """Return the pixel rows (from the top) that hold a pixel close to `rgb`."""
    close = np.all(np.abs(image[..., :3].astype(int) - rgb) < 60, axis=-1)
    return np.flatnonzero(close.any(axis=1))


def test_below_rendered_under_tick_labels_after_resize():
    fig, ax = _ticked_figure()
    ax.tick_params(axis="x", labelcolor=(1, 0, 0), labelsize=12)
    ax.tick_params(axis="y", labelleft=False)
    t = _table(ax, pd.DataFrame({"a": [1], "b": [2]}), [50, 10, 10])
    for cell in t.artist.get_celld().values():
        cell.set_facecolor((0, 0, 1))
    mtk.align_below(t, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    fig.canvas.draw()
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba())
    labels = _rows_of(image, (255, 0, 0))
    cells = _rows_of(image, (0, 0, 255))
    assert labels.size and cells.size
    # rows count down from the top: the table's first row lies below the labels
    assert cells.min() > labels.max() + PAD_PX - 2
    plt.close(fig)


# align_columns and align_rows with an axes, another table or a transform as target.

TWO_COLS = pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=["x", "y"])


def _x_spans(t, row=1):
    return [_bounds(t, row, col)[::2] for col in range(len(t.spec.drawn_cols))]


def _y_spans(t, col=1):
    return [_bounds(t, row, col)[1::2] for row in range(len(t.spec.drawn_rows))]


def test_align_columns_on_dates_below_axes():
    fig, ax = _figure()
    days = pd.date_range("2025-01-01", periods=3, freq="7D")
    ax.plot(days, [1, 2, 3])
    ax.set_xlim(days[0], days[-1])
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_columns(t, ax, days, side="below", pad=PAD_PT)
    fig.canvas.draw()
    # 14 days over 300 px: the edges are at 150, 300 and 450 px
    np.testing.assert_allclose(_x_spans(t), [(100, 150), (150, 300), (300, 450)])
    np.testing.assert_allclose(_bounds(t, 0, 1)[3], 200 - PAD_PX, atol=1e-6)
    plt.close(fig)


def test_dates_without_edges_or_bars_raise():
    fig, ax = _figure()
    days = pd.date_range("2025-01-01", periods=3, freq="7D")
    ax.plot(days, [1, 2, 3])
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_below(t, ax)
    with pytest.raises(ValueError, match="edges"):
        fig.canvas.draw()
    plt.close(fig)


def test_numbers_without_edges_or_bars_raise():
    fig, ax = _figure()
    ax.set_ylim(-1, 2)
    t = _table(ax, TWO_COLS, [50, 60, 60])
    mtk.align_beside(t, ax)
    with pytest.raises(ValueError, match="centres"):
        fig.canvas.draw()
    plt.close(fig)


def test_dates_default_edges_from_bars():
    fig, ax = _figure()
    days = pd.date_range("2025-01-08", periods=2, freq="7D")
    ax.bar(days, [1, 2], width=5)
    start = days[0] - pd.Timedelta(days=3.5)
    ax.set_xlim(start, start + pd.Timedelta(days=14))
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_below(t, ax, pad=PAD_PT)
    fig.canvas.draw()
    # bar centres 7 days apart: edges halfway, 3.5 days out at the ends;
    # 14 days over 300 px
    np.testing.assert_allclose(_x_spans(t), [(100, 150), (150, 300), (300, 450)])
    plt.close(fig)


def test_numbers_default_edges_from_grouped_bars():
    fig, ax = _figure()
    x = np.array([10.0, 20.0, 30.0])
    ax.bar(x - 2, [1, 2, 3], width=4)
    ax.bar(x + 2, [3, 2, 1], width=4)
    ax.set_xlim(5, 35)
    data = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
    t = _table(ax, data, [50, 10, 10, 10])
    mtk.align_below(t, ax, pad=PAD_PT)
    fig.canvas.draw()
    # group centres 10, 20, 30; edges 5, 15, 25, 35 at 10 px per unit
    expected = [(100, 150), (150, 250), (250, 350), (350, 450)]
    np.testing.assert_allclose(_x_spans(t), expected)
    plt.close(fig)


def test_beside_default_centres_from_barh():
    fig, ax = _figure()
    ax.barh([0, 1], [3, 4])
    ax.set_ylim(-1, 2)
    t = _table(ax, TWO_COLS, [50, 60, 60])
    mtk.align_beside(t, ax, pad=PAD_PT)
    fig.canvas.draw()
    _check(t, _beside_expected(150, 200, 360, (-1, 2)))
    plt.close(fig)


def test_categories_default_edges_count_must_match():
    fig, ax = _figure()
    ax.bar(["p", "q", "r"], [1, 2, 3])
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_below(t, ax)
    with pytest.raises(ValueError, match="3 categories"):
        fig.canvas.draw()
    plt.close(fig)


def test_categories_default_edges_without_bars():
    fig, ax = _figure()
    ax.plot(["p", "q"], [1, 2])
    ax.set_xlim(-0.5, 1.5)
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_below(t, ax, pad=PAD_PT)
    fig.canvas.draw()
    np.testing.assert_allclose(_x_spans(t), [(100, 150), (150, 300), (300, 450)])
    plt.close(fig)


def test_category_mapping_is_where_we_read_it():
    # private matplotlib API that the default edges of a category axis read
    fig, ax = _figure()
    ax.bar(["p", "q"], [1, 2])
    assert dict(ax.xaxis.units._mapping) == {"p": 0, "q": 1}
    plt.close(fig)


def test_align_above_axes():
    fig, ax = _figure()
    ax.set_xlim(0, 4)
    t = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_columns(t, ax, [1, 2, 4], side="above", pad=PAD_PT)
    fig.canvas.draw()
    top = 360 + PAD_PX + 3 * ROW_PX
    expected = [(top - (r + 1) * ROW_PX, top - r * ROW_PX) for r in range(3)]
    np.testing.assert_allclose(_y_spans(t), expected)
    np.testing.assert_allclose(_x_spans(t), [(175, 225), (225, 300), (300, 450)])
    plt.close(fig)


def _two_tables():
    fig, ax = _figure()
    ax.set_xlim(0, 4)
    # made first, so its layout runs before the one of the table it follows
    lower = _table(ax, TWO_COLS, [40, 10, 10])
    upper = _table(ax, TWO_COLS, [50, 10, 10])
    return fig, ax, upper, lower


def _check_two_tables(upper, lower, x0, y0, scale):
    edges = [x0 + e * scale for e in (1, 2, 4)]
    upper_cols = [(edges[0] - 50, edges[0]), (edges[0], edges[1]), (edges[1], edges[2])]
    lower_cols = [(edges[0] - 40, edges[0])] + upper_cols[1:]
    np.testing.assert_allclose(_x_spans(upper), upper_cols, atol=1e-6)
    np.testing.assert_allclose(_x_spans(lower), lower_cols, atol=1e-6)
    top = y0 - PAD_PX - 3 * ROW_PX - PAD_PX
    expected = [(top - (r + 1) * ROW_PX, top - r * ROW_PX) for r in range(3)]
    np.testing.assert_allclose(_y_spans(lower), expected, atol=1e-6)


def test_align_to_another_tables_columns():
    fig, ax, upper, lower = _two_tables()
    mtk.align_below(upper, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    mtk.align_columns(lower, upper, side="below", pad=PAD_PT)
    fig.canvas.draw()
    _check_two_tables(upper, lower, 150, 200, 75)
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    # axes: x 200-600 px, y 300-540 px
    _check_two_tables(upper, lower, 200, 300, 100)
    plt.close(fig)


def test_align_to_drawn_columns_of_another_table():
    fig, ax, upper, lower = _two_tables()
    mtk.align_below(upper, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    # data column a under the label column, b under b
    mtk.align_columns(lower, upper, [0, 2])
    fig.canvas.draw()
    spans = _x_spans(lower)
    np.testing.assert_allclose(spans[1:], [(175, 225), (300, 450)], atol=1e-6)
    np.testing.assert_allclose(spans[0], (135, 175), atol=1e-6)
    plt.close(fig)


def test_align_to_figure_fraction_keeps_rows():
    fig, ax = _figure()
    t = _table(ax, TWO_COLS, [50, 10, 10])
    fig.canvas.draw()
    rows_before = _y_spans(t)
    mtk.align_columns(t, fig.transFigure, [0.25, 0.5, 0.75])
    fig.canvas.draw()
    # the figure is 600 px wide
    np.testing.assert_allclose(_x_spans(t), [(100, 150), (150, 300), (300, 450)])
    np.testing.assert_allclose(_y_spans(t), rows_before)
    plt.close(fig)


def test_align_rows_to_figure_fraction():
    fig, ax = _figure()
    t = _table(ax, TWO_COLS, [50, 60, 60])
    fig.canvas.draw()
    cols_before = _x_spans(t)
    mtk.align_rows(t, fig.transFigure, [0.5, 0.25])
    fig.canvas.draw()
    # the figure is 400 px high: centres at 200 and 100 px
    spans = _y_spans(t)
    np.testing.assert_allclose([sum(s) / 2 for s in spans[1:]], [200, 100])
    np.testing.assert_allclose(spans[0], (212.5, 237.5))
    np.testing.assert_allclose(_x_spans(t), cols_before)
    plt.close(fig)


def test_align_checks_side():
    fig, ax = _figure()
    t = _table(ax, TWO_COLS, [50, 10, 10])
    with pytest.raises(ValueError, match="side"):
        mtk.align_columns(t, ax, [0, 1, 2], side="left")
    with pytest.raises(ValueError, match="side"):
        mtk.align_rows(t, ax, [0, 1], side="below")
    mtk.align_rows(t, ax, [0, 1], side="right")
    plt.close(fig)


def test_align_transform_needs_values_and_no_side():
    fig, ax = _figure()
    t = _table(ax, TWO_COLS, [50, 10, 10])
    with pytest.raises(ValueError, match="edges"):
        mtk.align_columns(t, fig.transFigure)
    with pytest.raises(ValueError, match="centers"):
        mtk.align_rows(t, fig.transFigure)
    with pytest.raises(ValueError, match="side"):
        mtk.align_columns(t, fig.transFigure, [0, 0.5, 1], side="below")
    with pytest.raises(TypeError, match="to must be"):
        mtk.align_columns(t, "figure", [0, 0.5, 1])
    plt.close(fig)


def test_table_follows_other_table_in_the_same_draw():
    fig = plt.figure(figsize=(6, 4), dpi=DPI)
    # the axes of `lower` draws first, before `upper` is laid out in its own axes
    ax_lower = fig.add_axes((0.25, 0.05, 0.5, 0.1))
    ax_lower.set_axis_off()
    ax = fig.add_axes(AX_RECT)
    ax.tick_params(labelbottom=False, labelleft=False)
    ax.set_xlim(0, 4)
    lower = _table(ax_lower, TWO_COLS, [40, 10, 10])
    upper = _table(ax, TWO_COLS, [50, 10, 10])
    mtk.align_below(upper, ax, col_edges=[1, 2, 4], pad=PAD_PT)
    mtk.align_columns(lower, upper)
    fig.canvas.draw()
    ax.set_xlim(0, 8)
    fig.canvas.draw()
    # read the cells as the draw left them: get_window_extent would lay out again
    cell = lower.artist[1, 2]
    box = Bbox.from_bounds(
        cell.get_x(), cell.get_y(), cell.get_width(), cell.get_height()
    ).transformed(lower.backend.get_transform())
    # 8 units over 150-450 px: edge 2 at 225 px, edge 4 at 300 px
    np.testing.assert_allclose((box.x0, box.x1), (225, 300), atol=1e-6)
    plt.close(fig)


def test_align_rejects_swapped_arguments():
    fig, ax = _figure()
    t = _table(ax, TWO_COLS, [50, 10, 10])
    other = _table(ax, TWO_COLS, [50, 10, 10])
    for target in (ax, other, fig.transFigure):
        with pytest.raises(TypeError, match="swapped"):
            mtk.align_columns(t, [0, 1, 2], target)
        with pytest.raises(TypeError, match="swapped"):
            mtk.align_rows(t, [0, 1], target)
    plt.close(fig)


@pytest.mark.parametrize("side", ["below", "above", "left", "right"])
def test_pad_stays_in_points_when_saved_at_another_dpi(side):
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    ax.set(xlim=(0, 2), ylim=(0, 2), xticks=[], yticks=[])
    data = pd.DataFrame([[1, 2], [3, 4]], index=["a", "b"], columns=["x", "y"])
    t = mtk.table(data, ax=ax, fontsize=9)
    if side in ("below", "above"):
        t.align_columns(ax, [0, 1, 2], side=side, pad=9)
    else:
        t.align_rows(ax, [1.5, 0.5], side=side, pad=9)
    gaps = []
    for dpi in (100, 400):
        fig.set_dpi(dpi)
        fig.canvas.draw()
        box = t.artist.get_window_extent(fig.canvas.get_renderer())
        gap = {
            "below": ax.bbox.y0 - box.y1,
            "above": box.y0 - ax.bbox.y1,
            "left": ax.bbox.x0 - box.x1,
            "right": box.x0 - ax.bbox.x1,
        }[side]
        gaps.append(gap * 72 / dpi)
    plt.close(fig)
    np.testing.assert_allclose(gaps, 9, atol=0.05)
