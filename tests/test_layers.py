"""Tests for the layers: drawn positions against hand-computed pixels."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize
from matplotlib.patches import Polygon

import mpltablekit as mtk
from mpltablekit._backend import FILL_ZORDER, TABLE_ZORDER
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the axes fills the figure and the table fills the
# axes: 3 drawn columns (label, a, b) and 3 drawn rows (header, x, y), each cell
# 400 / 3 px wide and 100 px high. One point is 100 / 72 px.
W, H = 400, 300
PT = 100 / 72


def _backend_param(name):
    """A back-end parameter, skipped with a reason if its package is missing."""
    if name == "matplotlib":
        return pytest.param(name)
    try:
        __import__(name)
    except ImportError:
        mark = pytest.mark.skip(reason=f"{name} is not installed (uv sync --group doc)")
        return pytest.param(name, marks=mark)
    return pytest.param(name)


# Every layer test runs on matplotlib's and on blume's table: one implementation.
BACKENDS = [_backend_param("matplotlib"), _backend_param("blume")]


@pytest.fixture(params=BACKENDS)
def drawn(request):
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, None]}, index=["x", "y"])
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1), backend=request.param)
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig, ax
    plt.close(fig)


def _cell_px(row, col, w=W, h=H):
    """Hand-computed pixel bounds (x0, y0, x1, y1) of a drawn cell."""
    return col / 3 * w, (2 - row) / 3 * h, (col + 1) / 3 * w, (3 - row) / 3 * h


def _resize(fig):
    """Double the figure size and draw: cells double, points stay."""
    fig.set_size_inches(8, 6)
    fig.canvas.draw()


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer()).extents


def _grow(bounds, px, py=None):
    py = px if py is None else py
    x0, y0, x1, y1 = bounds
    return x0 - px, y0 - py, x1 + px, y1 + py


# PatchLayer and its configurations


def test_shade_covers_cell_before_and_after_resize(drawn):
    t, fig, _ = drawn
    layer = mtk.shade(t.loc["y", "b"], facecolor="red").layers[-1]  # drawn (2, 2)
    np.testing.assert_allclose(_extent(layer.artist, fig), _cell_px(2, 2))
    _resize(fig)
    np.testing.assert_allclose(_extent(layer.artist, fig), _cell_px(2, 2, 2 * W, 2 * H))


def test_patch_sits_between_fill_and_text(drawn):
    t, _, _ = drawn
    shade = mtk.shade(t.loc["x", "a"]).layers[-1]
    heat = mtk.heat(t.loc[:, "a"]).layers[-1]
    assert FILL_ZORDER < shade.artist.get_zorder() < TABLE_ZORDER
    assert FILL_ZORDER < heat.layers[0].artist.get_zorder() < TABLE_ZORDER


def _red_at(fig, x, y):
    """Return True if the pixel at window (x, y) is red, not black or white."""
    fig.canvas.draw()
    rgb = np.asarray(fig.canvas.buffer_rgba())[:, :, :3] / 255
    r, g, b = rgb[rgb.shape[0] - 1 - int(y), int(x)]
    return bool(r > 0.6 and g < 0.4 and b < 0.4)


# the left edge of drawn cell (1, 1) at its middle height: a black cell border
EDGE = (W / 3, 1.5 / 3 * H)


@pytest.mark.parametrize(
    "draw",
    [
        lambda sel: sel.outline(edgecolor="red", linewidth=2).layers[-1],
        lambda sel: sel.outline("round", edgecolor="red", linewidth=2).layers[-1],
        lambda sel: mtk.highlight_max(
            sel, edgecolor="red", fill=False, linewidth=2
        ).layers[-1],
        lambda sel: mtk.PatchLayer(sel, facecolor="none", edgecolor="red", lw=2),
        lambda sel: sel.rule("left", color="red", linewidth=2).layers[-1],
    ],
    ids=["outline", "round", "highlight", "facecolor-none", "rule"],
)
def test_edge_only_layer_draws_over_the_cell_border(drawn, draw):
    t, fig, _ = drawn
    assert not _red_at(fig, *EDGE)  # the black border alone
    draw(t.loc[["x"], ["a"]])  # drawn (1, 1)
    assert _red_at(fig, *EDGE)


def test_filled_patch_stays_below_the_cell_border(drawn):
    t, fig, _ = drawn
    t.loc[["x"], ["a"]].shade(facecolor="red", edgecolor="red", linewidth=2)
    assert not _red_at(fig, *EDGE)


def test_box_pad_is_in_points_and_does_not_scale_with_figure(drawn):
    t, fig, _ = drawn
    layer = mtk.outline(t.cells[1:3, 1:3], "box", pad=3).layers[
        -1
    ]  # rows 1-2, cols 1-2
    block = (W / 3, 0, W, 2 * H / 3)
    np.testing.assert_allclose(_extent(layer.artist, fig), _grow(block, 3 * PT))
    _resize(fig)
    block2 = tuple(2 * v for v in block)
    np.testing.assert_allclose(_extent(layer.artist, fig), _grow(block2, 3 * PT))


def test_pad_follows_dpi(drawn):
    t, fig, _ = drawn
    layer = mtk.outline(t.loc["x", "a"], "box", pad=(6, 0)).layers[-1]  # drawn (1, 1)
    fig.set_dpi(200)
    fig.canvas.draw()
    expected = _grow(_cell_px(1, 1, 2 * W, 2 * H), 6 * 200 / 72, 0)
    np.testing.assert_allclose(_extent(layer.artist, fig), expected)


def test_ellipse_fills_padded_box(drawn):
    t, fig, _ = drawn
    layer = mtk.outline(t.loc["y", "a"], "ellipse", pad=2).layers[-1]  # drawn (2, 1)
    assert not layer.artist.get_fill()
    np.testing.assert_allclose(
        _extent(layer.artist, fig), _grow(_cell_px(2, 1), 2 * PT), atol=1e-6
    )


@pytest.mark.parametrize("pad", [0, -2, (4, 1)])
def test_circle_inside_fits_the_shorter_side(drawn, pad):
    t, fig, _ = drawn
    cell = t.loc["x", "a"]
    cell.outline("circle", inside=True, pad=pad)
    layer = cell.layers["outline"][-1]
    pad_x, pad_y = np.broadcast_to(pad, 2)
    for size in (None, (9, 3), (3, 9)):
        if size:
            fig.set_size_inches(size)
        fig.canvas.draw()
        circle, box = layer.artist.get_window_extent(), cell.get_window_extent()
        points = fig.dpi / 72
        side = min(box.width + 2 * pad_x * points, box.height + 2 * pad_y * points)
        assert circle.width == pytest.approx(side)
        assert circle.height == pytest.approx(side)
        middle = [(box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2]
        assert [circle.x0 + side / 2, circle.y0 + side / 2] == pytest.approx(middle)


def test_inside_needs_a_circle_and_square_a_known_value(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="draws a circle"):
        t.loc["x", "a"].outline("box", inside=True)
    with pytest.raises(ValueError, match="square 'outside'"):
        mtk.selection_transform(t.loc["x", "a"], square="outside")


def test_circle_is_round_on_screen_before_and_after_resize(drawn):
    t, fig, _ = drawn
    layer = mtk.outline(t.loc["x", "a"], "circle").layers[
        -1
    ]  # drawn (1, 1): 400/3 x 100
    for scale in (1, 2):
        if scale == 2:
            _resize(fig)
        x0, y0, x1, y1 = _cell_px(1, 1, scale * W, scale * H)
        side = scale * W / 3
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        expected = (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)
        np.testing.assert_allclose(_extent(layer.artist, fig), expected, atol=1e-6)


def test_round_box_follows_cells_and_keeps_its_radius(drawn):
    t, fig, _ = drawn
    layer = mtk.outline(t.loc["x", "b"], "round", pad=2, rounding=5).layers[
        -1
    ]  # (1, 2)
    patch = layer.artist
    np.testing.assert_allclose(_extent(patch, fig), _grow(_cell_px(1, 2), 2 * PT))
    assert patch.get_boxstyle().rounding_size == pytest.approx(5 * PT)
    _resize(fig)
    expected = _grow(_cell_px(1, 2, 2 * W, 2 * H), 2 * PT)
    np.testing.assert_allclose(_extent(patch, fig), expected)
    assert patch.get_boxstyle().rounding_size == pytest.approx(5 * PT)


def test_add_patch_rejects_unknown_kind(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="'star'"):
        mtk.outline(t.loc["x", "a"], "star")


def test_span_covers_block_and_centres_its_text(drawn):
    t, fig, _ = drawn
    layer = mtk.span(t.cells[0, 1:3], "a and b").layers[-1]  # header row, cols 1-2
    rect, text = layer.artists
    block = (W / 3, 2 * H / 3, W, H)
    np.testing.assert_allclose(_extent(rect, fig), block)
    assert rect.get_zorder() > TABLE_ZORDER
    assert text.get_zorder() > rect.get_zorder()
    anchor = text.get_transform().transform(text.get_position())
    np.testing.assert_allclose(anchor, ((W / 3 + W) / 2, 5 * H / 6))
    assert text.get_text() == "a and b"


def test_span_takes_the_corner_cell_text_and_fill(drawn):
    t, _, _ = drawn
    t.artist[1, 1].set_facecolor("yellow")
    layer = mtk.span(t.cells[1:3, 1]).layers[-1]  # cells (1, 1) and (2, 1)
    rect, text = layer.artists
    assert text.get_text() == "1.0"
    np.testing.assert_allclose(rect.get_facecolor(), (1, 1, 0, 1))


def _look(text):
    return (
        text.get_text(),
        text.get_color(),
        text.get_fontweight(),
        text.get_fontstyle(),
        text.get_fontfamily(),
        text.get_fontsize(),
    )


def test_span_takes_the_font_and_colour_of_the_corner_cell_text(drawn):
    t, _, _ = drawn
    header = t.cells[0, 1:3]
    header.set(color="red", fontweight="bold", fontstyle="italic", family="serif")
    _, text = mtk.span(header).layers[-1].artists
    size = t.artist[0, 1].get_text().get_fontsize()
    assert _look(text) == ("a", "red", "bold", "italic", ["serif"], size)
    # the span has a font of its own: a later change does not reach the cell
    text.set_fontweight("light")
    assert t.artist[0, 1].get_text().get_fontweight() == "bold"


def test_span_properties_win_over_the_cell_text(drawn):
    t, _, _ = drawn
    header = t.cells[0, 1:3]
    header.set(fontweight="bold", fontstyle="italic")
    mtk.span(header, "both", weight="light", color="blue", fontsize=7)
    _, text = t.layers["span"][-1].artists
    assert _look(text)[:4] == ("both", "blue", "light", "italic")
    assert text.get_fontsize() == 7


@pytest.mark.parametrize("header", [None, mtk.boxed, mtk.booktabs])
def test_span_over_a_spanning_header_label_shows_the_label(header):
    columns = pd.MultiIndex.from_product([["2025"], ["Q1", "Q2"]])
    fig, ax = plt.subplots()
    t = mtk.table(pd.DataFrame([[1, 2]], columns=columns), ax=ax, header=header)
    label = t.header[0, "2025"]
    label.set(color="red", fontweight="bold")
    rect, text = mtk.span(label).layers["span"][-1].artists
    (covered,) = [a for a in ax.texts if a is not text and a.get_text() == "2025"]
    plt.close(fig)
    # the span hides the label of the table, or both texts would show
    assert covered.get_zorder() < rect.get_zorder()
    assert _look(text)[:3] == ("2025", "red", "bold")


@pytest.mark.parametrize("backend", BACKENDS)
def test_span_keeps_the_booktabs_top_rule_visible(backend):
    fig = plt.figure(figsize=(4, 3), dpi=300)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    t = mtk.table(
        data, ax=ax, bbox=(0.1, 0.1, 0.8, 0.8), header=mtk.booktabs, backend=backend
    )
    t.cells[0, :].span(facecolor="yellow")
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())[:, :, :3] / 255
    # the rule (0.8 pt, about 3 px here) is centred on the top edge of the table,
    # at 10 % of the height from the top; the span covers its lower half
    top = round(0.1 * pixels.shape[0])
    below_edge = pixels[top + 1, pixels.shape[1] // 2]
    plt.close(fig)
    np.testing.assert_allclose(below_edge, (0, 0, 0), atol=0.1)


# PathLayer and rules


def test_rule_trimmed_below_header_before_and_after_resize(drawn):
    t, fig, _ = drawn
    layer = mtk.rule(t.cells[0, :], "below", trim=6).layers[-1]
    for scale in (1, 2):
        if scale == 2:
            _resize(fig)
        line = layer.artist
        xy = line.get_transform().transform(line.get_xydata())
        y = 2 / 3 * scale * H
        expected = [(6 * PT, y), (scale * W - 6 * PT, y)]
        np.testing.assert_allclose(xy, expected, atol=1e-9)


def test_rule_right_of_column(drawn):
    t, _, _ = drawn
    line = mtk.rule(t.cells[:, 0], "right").layers[-1].artist
    xy = line.get_transform().transform(line.get_xydata())
    np.testing.assert_allclose(xy, [(W / 3, 0), (W / 3, H)], atol=1e-9)


def test_rule_rejects_unknown_edge(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="'top'"):
        mtk.rule(t.cells[0, :], "top")


# TextLayer and notes


def test_text_layer_offset_in_points(drawn):
    t, fig, _ = drawn
    layer = mtk.TextLayer(t.loc["x", "b"], "a", (1, 1), offset=(-3, -2))  # (1, 2)
    text = layer.artist
    _, _, x1, y1 = _cell_px(1, 2)
    anchor = text.get_transform().transform(text.get_position())
    np.testing.assert_allclose(anchor, (x1 - 3 * PT, y1 - 2 * PT))
    _resize(fig)
    _, _, x1, y1 = _cell_px(1, 2, 2 * W, 2 * H)
    anchor = text.get_transform().transform(text.get_position())
    np.testing.assert_allclose(anchor, (x1 - 3 * PT, y1 - 2 * PT))


def test_note_below_table_left_aligned(drawn):
    t, fig, _ = drawn
    note = mtk.add_note(t, "Source: test.", pad=5).artist
    fig.canvas.draw()
    box = note.get_window_extent()
    np.testing.assert_allclose((box.x0, box.y1), (0, -5 * PT), atol=1e-6)
    _resize(fig)
    box = note.get_window_extent()
    np.testing.assert_allclose((box.x0, box.y1), (0, -5 * PT), atol=1e-6)


def test_note_above_table_right_aligned(drawn):
    t, fig, _ = drawn
    note = mtk.add_note(t, "n", side="above", loc="right", pad=2).artist
    fig.canvas.draw()
    box = note.get_window_extent()
    np.testing.assert_allclose((box.x1, box.y0), (W, H + 2 * PT), atol=1e-6)


# LinkLayer and annotate


def test_annotate_has_matplotlib_signature_and_points_at_cell(drawn):
    t, fig, _ = drawn
    sel = t.loc["y", "a"]  # drawn (2, 1)
    layer = mtk.annotate(
        sel,
        "note",
        (1, 0.5),
        (10, 0),
        textcoords="offset points",
        arrowprops={"arrowstyle": "->"},
    ).layers[-1]
    ann = layer.artist
    for scale in (1, 2):
        if scale == 2:
            _resize(fig)
        renderer = fig.canvas.get_renderer()
        _, y0, x1, y1 = _cell_px(2, 1, scale * W, scale * H)
        xy = ann._get_xy(renderer, ann.xy, ann.xycoords)
        np.testing.assert_allclose(xy, (x1, (y0 + y1) / 2))
    assert ann.get_text() == "note"


def test_link_layer_connects_cell_to_point_of_other_axes(drawn):
    t, _, ax = drawn
    layer = mtk.LinkLayer(
        t.loc["x", "a"], (1, 0.5), to=(0.5, 0.5), to_coords=ax.transAxes
    )
    patch = layer.artist
    _, y0, x1, y1 = _cell_px(1, 1)
    xy_a = patch._get_xy(patch.xy1, patch.coords1, patch.axesA)
    np.testing.assert_allclose(xy_a, (x1, (y0 + y1) / 2))


def test_link_layer_needs_text_or_target(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="exactly one"):
        mtk.LinkLayer(t.loc["x", "a"])


# AxesLayer


def test_axes_layer_follows_cell_with_pad(drawn):
    t, fig, _ = drawn
    layer = mtk.AxesLayer(t.loc["x", "b"], pad=(-6, -3))  # drawn (1, 2)
    for scale in (1, 2):
        if scale == 2:
            _resize(fig)
        else:
            fig.canvas.draw()
        expected = _grow(_cell_px(1, 2, scale * W, scale * H), -6 * PT, -3 * PT)
        position = layer.ax.get_position().extents * np.tile(fig.bbox.size, 2)
        np.testing.assert_allclose(position, expected, atol=1e-6)


# map_cells and heat


def test_map_cells_one_layer_per_value_with_value_params(drawn):
    t, fig, _ = drawn
    seen = []

    def color(value):
        seen.append(value)
        return "red" if value > 1.5 else "blue"

    group = mtk.map_cells(
        mtk.PatchLayer, t.loc[:, :], facecolor=color, na_action="ignore"
    ).layers[-1]
    # b at y is missing: three cells of four
    assert seen == [1.0, 3.0, 2.0]
    assert len(group.layers) == 3
    np.testing.assert_allclose(_extent(group.layers[2].artist, fig), _cell_px(2, 1))
    reds = [layer.artist.get_facecolor()[0] for layer in group.layers]
    assert reds == [0, 1, 1]


def test_map_cells_maps_missing_values_too_by_default(drawn):
    t, fig, _ = drawn
    seen = []

    def color(value):
        seen.append(value)
        return "red" if pd.isna(value) else "blue"

    group = mtk.map_cells(mtk.PatchLayer, t.loc[:, :], facecolor=color).layers[-1]
    # all four cells, b at y (drawn (2, 2)) missing
    assert seen[:3] == [1.0, 3.0, 2.0]
    assert len(seen) == 4
    assert pd.isna(seen[3])
    assert len(group.layers) == 4
    np.testing.assert_allclose(_extent(group.layers[3].artist, fig), _cell_px(2, 2))
    assert group.layers[3].artist.get_facecolor()[:3] == (1, 0, 0)


def test_map_cells_na_action_ignore_skips_missing_values(drawn):
    t, _, _ = drawn
    group = mtk.map_cells(mtk.PatchLayer, t.loc[:, :], na_action="ignore").layers[-1]
    assert len(group.layers) == 3


def test_map_cells_rejects_other_na_action(drawn):
    t, _, _ = drawn
    with pytest.raises(ValueError, match="na_action"):
        mtk.map_cells(mtk.PatchLayer, t.loc[:, :], na_action="drop")


def test_map_cells_takes_a_user_layer_from_a_plain_artist(drawn):
    t, fig, _ = drawn

    def corner(selection, color):
        return mtk.PatchLayer(
            selection, Polygon([(0.5, 1), (1, 1), (1, 0.5)]), color=color
        )

    group = mtk.map_cells(corner, t.loc["x", :], color="red").layers[-1]
    patch = group.layers[1].artist  # cell (1, 2)
    x0, y0, x1, y1 = _cell_px(1, 2)
    expected = ((x0 + x1) / 2, (y0 + y1) / 2, x1, y1)
    np.testing.assert_allclose(_extent(patch, fig), expected)


def test_heat_colours_by_value_and_skips_missing(drawn):
    t, fig, _ = drawn
    group = mtk.heat(t.loc[:, :], cmap="viridis").layers[-1]
    cmap = matplotlib.colormaps["viridis"]
    # values 1, 3, 2 (missing skipped); scale 1..3
    expected = [cmap(0.0), cmap(1.0), cmap(0.5)]
    got = [layer.artist.get_facecolor() for layer in group.layers]
    np.testing.assert_allclose(got, expected)
    assert (group.mappable.norm.vmin, group.mappable.norm.vmax) == (1, 3)
    np.testing.assert_allclose(_extent(group.layers[1].artist, fig), _cell_px(1, 2))


def test_heat_by_row_scales_each_row(drawn):
    t, _, _ = drawn
    group = mtk.heat(t.loc["x", :], cmap="viridis", by="row").layers[-1]
    cmap = matplotlib.colormaps["viridis"]
    got = [layer.artist.get_facecolor() for layer in group.layers]
    np.testing.assert_allclose(got, [cmap(0.0), cmap(1.0)])
    assert group.mappable is None


def test_heat_with_norm(drawn):
    t, _, _ = drawn
    group = mtk.heat(t.loc["x", "a"], cmap="viridis", norm=Normalize(0, 4)).layers[-1]
    cmap = matplotlib.colormaps["viridis"]
    np.testing.assert_allclose(group.artist.get_facecolor(), cmap(0.25))


# removal


def test_remove_takes_artists_out(drawn):
    t, _, ax = drawn
    layer = mtk.span(t.cells[0, 1:3], "s").layers[-1]
    n = len(ax.get_children())
    layer.remove()
    assert len(ax.get_children()) == n - 2
    assert layer.artists == []


# Selection and Table delegates


@pytest.mark.parametrize(
    ("method", "args", "kind"),
    [
        ("shade", (), mtk.PatchLayer),
        ("span", ("s",), mtk.LayerGroup),
        ("outline", ("circle",), mtk.PatchLayer),
        ("annotate", ("n",), mtk.LinkLayer),
        ("rule", ("above",), mtk.PathLayer),
        ("heat", (), mtk.LayerGroup),
    ],
)
def test_selection_methods_delegate_to_layers(drawn, method, args, kind):
    t, fig, _ = drawn
    sel = t.loc["x", "a"]  # drawn (1, 1)
    assert getattr(sel, method)(*args) is sel
    layer = sel.layers[-1]
    assert isinstance(layer, kind)
    assert layer.selection is sel


def test_table_add_note_delegates(drawn):
    t, fig, _ = drawn
    note = t.add_note("Source: test.", pad=5).artist
    fig.canvas.draw()
    box = note.get_window_extent()
    np.testing.assert_allclose((box.x0, box.y1), (0, -5 * PT), atol=1e-6)


# Selections with gaps (title rows between the selected cells)


@pytest.fixture(params=BACKENDS)
def titled(request):
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    index = pd.MultiIndex.from_tuples(
        [("Fruit", "Apples"), ("Fruit", "Pears"), ("Dairy", "Milk"), ("Dairy", "Feta")]
    )
    data = pd.DataFrame({"Q1": [1.0, 2.0, 3.0, 4.0], "Q2": [5.0, 6, 7, 8]}, index=index)
    # 7 drawn rows (header, title, 2 body, title, 2 body) of 300 / 7 px, 3 columns
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1), backend=request.param)
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    yield t, fig
    plt.close(fig)


def _titled_px(row, col, w=W, h=H):
    return col / 3 * w, (6 - row) / 7 * h, (col + 1) / 3 * w, (7 - row) / 7 * h


def test_map_cells_one_artist_per_drawn_cell_across_title_rows(titled):
    t, fig = titled
    sel = t.iloc[:, 0]  # drawn rows 2, 3, 5, 6 of column 1; title row 4 between
    group = mtk.map_cells(mtk.shade, sel).layers[-1]
    assert [layer.selection.positions for layer in group.layers] == [
        ((2, 1),),
        ((3, 1),),
        ((5, 1),),
        ((6, 1),),
    ]
    for scale in (1, 2):
        if scale == 2:
            _resize(fig)
        extents = [_extent(layer.artist, fig) for layer in group.layers]
        expected = [_titled_px(r, 1, scale * W, scale * H) for r in (2, 3, 5, 6)]
        np.testing.assert_allclose(extents, expected)


def test_shade_on_selection_with_gap_covers_the_union_box(titled):
    t, fig = titled
    layer = t.iloc[:, 0].shade().layers[-1]
    x0, y0, _, _ = _titled_px(6, 1)
    _, _, x1, y1 = _titled_px(2, 1)
    np.testing.assert_allclose(_extent(layer.artist, fig), (x0, y0, x1, y1))


@pytest.mark.parametrize("ha", ["left", "right"])
def test_span_keeps_the_pad_set_on_its_cells(drawn, ha):
    t, fig, _ = drawn
    # 1.5 em of 10 pt on each side; the span takes that of the cell at its edge
    t.cells[1, 1:3].set(pad=1.5, fontsize=10)
    t.cells[1, 1:3].span("spanned", ha=ha)
    fig.canvas.draw()
    text = t.layers["span"][-1].layers[1].artist.get_window_extent()
    x0, _, _, _ = _cell_px(1, 1)
    _, _, x1, _ = _cell_px(1, 2)
    gap = text.x0 - x0 if ha == "left" else x1 - text.x1
    assert gap == pytest.approx(15 * PT, abs=1)


@pytest.mark.parametrize("where", ["below", "left"])
def test_rule_ends_at_the_edges_of_its_cells(where):
    _, ax = plt.subplots()
    t = mtk.table(pd.DataFrame({"a": [1], "b": [2]}), ax=ax)
    line = t.loc[0, "a"].rule(where, linewidth=9).layers[-1].artist
    # "projecting", matplotlib's default, adds half the line width at each end
    assert line.get_solid_capstyle() == "butt"


def test_rule_takes_a_cap_style():
    _, ax = plt.subplots()
    t = mtk.table(pd.DataFrame({"a": [1], "b": [2]}), ax=ax)
    line = t.loc[0, "a"].rule(solid_capstyle="round").layers[-1].artist
    assert line.get_solid_capstyle() == "round"
