"""Tests for data bars and icons: drawn positions against hand-computed pixels."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import Normalize, to_rgba

import mpltablekit as mtk
from mpltablekit._backend import FILL_ZORDER, TABLE_ZORDER
from tests.sizing import equal_columns

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the table fills it: 3 drawn columns (label, a, b)
# and 3 drawn rows (header, x, y), each cell 400 / 3 px wide and 100 px high.
# One point is 100 / 72 px.
W, H = 400, 300
CW, CH = W / 3, H / 3
PT = 100 / 72


def _backend_param(name):
    if name == "matplotlib":
        return pytest.param(name)
    try:
        __import__(name)
    except ImportError:
        mark = pytest.mark.skip(reason=f"{name} is not installed (uv sync --group doc)")
        return pytest.param(name, marks=mark)
    return pytest.param(name)


BACKENDS = [_backend_param("matplotlib"), _backend_param("blume")]


def _draw(data, backend):
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1), backend=backend)
    equal_columns(t)  # hand-computed grid of equal columns
    fig.canvas.draw()
    return t, fig


@pytest.fixture(params=BACKENDS)
def drawn(request):
    # values 1, 2 / 3, NaN: the shared scale is 0 to 3
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, None]}, index=["x", "y"])
    t, fig = _draw(data, request.param)
    yield t, fig
    plt.close(fig)


@pytest.fixture(params=BACKENDS)
def signed(request):
    # values -1, 2 / 0.5, -0.5: the shared scale is -1 to 2, zero at a third
    data = pd.DataFrame({"a": [-1.0, 2.0], "b": [0.5, -0.5]}, index=["x", "y"])
    t, fig = _draw(data, request.param)
    yield t, fig
    plt.close(fig)


def _extent(artist, fig):
    return artist.get_window_extent(fig.canvas.get_renderer()).extents


def _bar_px(row, col, start, stop, pad=2, height=0.6, w=CW, h=CH):
    """Pixel bounds of a bar from `start` to `stop` (fractions of the padded cell)."""
    x0 = col * w + pad * PT
    inner = w - 2 * pad * PT
    y0 = (2 - row) * h + (1 - height) / 2 * h
    return x0 + start * inner, y0, x0 + stop * inner, y0 + height * h


# Data bars


def test_data_bars_share_one_scale_and_skip_nan(drawn):
    t, fig = drawn
    group = mtk.data_bars(t.loc[:, :]).layers[-1]
    # 3 values, NaN skipped; no zero line, the scale starts at 0
    assert [layer.selection.positions for layer in group.layers] == [
        ((1, 1),),
        ((1, 2),),
        ((2, 1),),
    ]
    extents = [_extent(layer.artist, fig) for layer in group.layers]
    expected = [
        _bar_px(1, 1, 0, 1 / 3),
        _bar_px(1, 2, 0, 1),
        _bar_px(2, 1, 0, 2 / 3),
    ]
    np.testing.assert_allclose(extents, expected)


def test_data_bars_follow_the_cells_after_resize(drawn):
    t, fig = drawn
    group = mtk.data_bars(t.loc["x", "b"], height=0.5, pad=4).layers[
        -1
    ]  # value 3, full width
    fig.set_size_inches(8, 6)
    fig.canvas.draw()
    expected = _bar_px(1, 2, 0, 1, pad=4, height=0.5, w=2 * CW, h=2 * CH)
    np.testing.assert_allclose(_extent(group.layers[0].artist, fig), expected)


def test_data_bars_sit_above_the_fill_and_below_the_text(drawn):
    t, _ = drawn
    bar = mtk.data_bars(t.loc[:, "a"]).layers[0].artist
    assert FILL_ZORDER < bar.get_zorder() < TABLE_ZORDER


def test_data_bars_with_negative_values_start_at_a_zero_line(signed):
    t, fig = signed
    group = mtk.data_bars(t.loc[:, :], color="blue", negative_color="red").layers[-1]
    bars = [layer.artist for layer in group["bars"]]
    zero = 1 / 3
    expected = [
        _bar_px(1, 1, 0, zero),  # -1
        _bar_px(1, 2, zero, zero + 0.5 / 3),  # 0.5
        _bar_px(2, 1, zero, 1),  # 2
        _bar_px(2, 2, zero - 0.5 / 3, zero),  # -0.5
    ]
    np.testing.assert_allclose([_extent(b, fig) for b in bars], expected)
    colors = [to_rgba(b.get_facecolor()) for b in bars]
    assert colors == [to_rgba(c) for c in ("red", "blue", "blue", "red")]
    # one zero line per cell, through the zero of the scale, the cell's full height
    lines = list(group["zero_lines"])
    assert len(lines) == 4
    for layer in lines:
        row, col = layer.selection.positions[0]
        x = _bar_px(row, col, zero, zero)[0]
        y0, y1 = (2 - row) * CH, (3 - row) * CH
        np.testing.assert_allclose(_extent(layer.artist, fig), (x, y0, x, y1))


def test_data_bars_without_zero_line(signed):
    t, _ = signed
    group = mtk.data_bars(t.loc[:, :], zero_line=False).layers[-1]
    assert len(group["zero_lines"]) == 0
    assert len(group.layers) == 4


def test_data_bars_with_fixed_limits_clip_to_the_cell(drawn):
    t, fig = drawn
    group = mtk.data_bars(t.loc["x", :], vmin=0, vmax=2).layers[-1]  # 1 and 3
    extents = [_extent(layer.artist, fig) for layer in group.layers]
    np.testing.assert_allclose(extents, [_bar_px(1, 1, 0, 0.5), _bar_px(1, 2, 0, 1)])


def test_data_bars_reject_a_selection_without_numbers(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="no numeric value"):
        mtk.data_bars(t.header[:])


# Icons


def test_add_icons_picks_glyph_and_colour_by_threshold(drawn):
    t, fig = drawn
    group = mtk.icons(
        t.loc[:, :], [1.5, 3], ["L", "M", "H"], colors=["red", "grey", "blue"]
    ).layers[-1]
    texts = [layer.artist for layer in group.layers]
    # 1 < 1.5: L; 2 in [1.5, 3): M; 3 >= 3: H; NaN: nothing
    assert [a.get_text() for a in texts] == ["L", "H", "M"]
    assert [a.get_color() for a in texts] == ["red", "blue", "grey"]
    # left of the cell, 3 points in, centred in the row
    x0, y0, _, y1 = _extent(texts[0], fig)
    assert x0 == pytest.approx(CW + 3 * PT)
    assert (y0 + y1) / 2 == pytest.approx(1.5 * CH, abs=1.5)


def test_add_icons_on_the_right(drawn):
    t, fig = drawn
    icon = mtk.icons(t.loc["x", "a"], [0], ["o", "+"], loc="right").layers[0]
    assert _extent(icon.artist, fig)[2] == pytest.approx(2 * CW - 3 * PT)


def test_add_icons_needs_one_icon_more_than_thresholds(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="one icon more"):
        mtk.icons(t.loc[:, :], [1, 2], ["a", "b"])


def test_delta_arrows_by_sign_and_none_at_zero():
    data = pd.DataFrame({"d": [1.5, -0.2, 0.0, None]}, index=list("wxyz"))
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1))
    equal_columns(t)  # hand-computed grid of equal columns
    group = mtk.delta_arrows(t.loc[:, "d"], colors=("blue", "red")).layers[-1]
    arrows = [layer.artist for layer in group.layers]
    assert [a.get_text() for a in arrows] == ["▲", "▼"]
    assert [a.get_color() for a in arrows] == ["blue", "red"]
    assert [layer.selection.positions for layer in group.layers] == [
        ((1, 1),),
        ((2, 1),),
    ]
    plt.close(fig)


@pytest.mark.parametrize(
    ("method", "args"),
    [("data_bars", ()), ("icons", ([2], ["a", "b"])), ("delta_arrows", ())],
)
def test_selection_methods_delegate(drawn, method, args):
    t, _ = drawn
    sel = t.loc[:, "a"]
    assert getattr(sel, method)(*args) is sel
    group = sel.layers[-1]
    assert isinstance(group, mtk.LayerGroup)
    assert group.selection is sel


# ---- bars beside the texts, shared colour scales


@pytest.fixture
def scores():
    data = pd.DataFrame({"a": [10.0, 5.0, None], "b": [1.0, 2.0, 3.0]}, index=[*"xyz"])
    fig, ax = plt.subplots(figsize=(6, 3), dpi=100)
    ax.axis("off")
    yield mtk.table(data, ax=ax, fontsize=10)
    plt.close(fig)


@pytest.mark.parametrize("loc", ["left", "right"])
def test_bars_in_the_layout_stand_beside_the_text(scores, loc):
    scores.loc[:, "a"].data_bars(in_layout=True, loc=loc, width=40, pad=2)
    fig = scores.artist.figure
    fig.canvas.draw()
    group = scores.layers["data_bars"][-1]
    cell = scores.loc["x", "a"].get_window_extent()
    bar = group["bars"][0].artist.get_window_extent()
    text = group["texts"][0].box.get_children()
    holder = text[1] if loc == "left" else text[0]
    words = holder.get_window_extent(fig.canvas.get_renderer())
    # the largest value fills the 40 pt scale, 2 pt from the edge
    assert bar.width == pytest.approx(40 * PT)
    if loc == "left":
        assert bar.x0 == pytest.approx(cell.x0 + 2 * PT)
        assert bar.x1 < words.x0
    else:
        assert bar.x1 == pytest.approx(cell.x1 - 2 * PT)
        assert words.x1 < bar.x0
    half = group["bars"][1].artist.get_window_extent()
    assert half.width == pytest.approx(20 * PT)


def test_bars_in_the_layout_scale_with_the_font(scores):
    scores.loc[:, "a"].data_bars(in_layout=True, width=40)
    scores.loc[:, "a"].set(fontsize=5)
    scores.artist.figure.canvas.draw()
    bar = scores.layers["data_bars"][-1]["bars"][0].artist
    assert bar.get_window_extent().width == pytest.approx(20 * PT)


def test_a_cell_without_a_bar_keeps_its_text_in_line(scores):
    scores.loc[:, "a"].data_bars(in_layout=True)
    group = scores.layers["data_bars"][-1]
    assert (len(group["bars"]), len(group["texts"])) == (2, 3)


def test_text_keys_raise_after_bars_in_the_layout(scores):
    scores.loc[:, "a"].data_bars(in_layout=True)
    with pytest.raises(ValueError, match="data_bars"):
        scores.loc[:, "a"].bold()


def test_data_bars_refuses_an_unknown_loc(scores):
    with pytest.raises(ValueError, match="loc 'top'"):
        scores.loc[:, "a"].data_bars(loc="top")


def test_one_norm_gives_one_scale(scores):
    norm = Normalize(0, 20)
    scores.loc[:, "a"].data_bars(cmap="viridis", norm=norm)
    scores.loc[:, "a"].icons([7], ["v", "^"], cmap="viridis", norm=norm)
    scores.loc[:, "a"].heat("viridis", norm)
    bars, icons, heat = (scores.layers[k][-1] for k in ("data_bars", "icons", "heat"))
    half = matplotlib.colormaps["viridis"](0.5)  # 10 of 0 to 20
    assert bars["bars"][0].artist.get_facecolor() == half
    assert icons[0].artist.get_color() == half
    assert heat[0].artist.get_facecolor() == half
    assert bars.mappable.norm is icons.mappable.norm is heat.mappable.norm is norm
    # the bar's length takes the limits of the norm too
    assert bars["bars"][0].artist.get_width() == pytest.approx(0.5)


@pytest.mark.parametrize("verb", ["heat", "data_bars"])
def test_a_norm_without_limits_takes_them_from_all_values(scores, verb):
    norm = Normalize()
    getattr(scores.loc[:, "b"], verb)(cmap="viridis", norm=norm)
    assert (norm.vmin, norm.vmax) == (1, 3)


def test_icons_take_colors_or_a_scale_not_both(scores):
    with pytest.raises(ValueError, match="not both"):
        scores.loc[:, "a"].icons([7], ["v", "^"], colors=["r", "b"], cmap="viridis")


def test_marks_without_a_scale_have_no_mappable(scores):
    scores.loc[:, "a"].data_bars()
    assert scores.layers["data_bars"][-1].mappable is None
