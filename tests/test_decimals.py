"""Decimal alignment, readable text colours, and texts under a span."""

import io

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_hex
from matplotlib.text import Text

import mpltablekit as mtk
from mpltablekit._decimals import split_at


@pytest.fixture
def fig():
    figure = plt.figure(figsize=(6, 4), dpi=100)
    yield figure
    plt.close(figure)


def _table(fig, column, **kwargs):
    kwargs.setdefault("fontsize", 10)
    ax = fig.add_subplot()
    ax.axis("off")
    return mtk.table(pd.DataFrame({"x": column}), ax=ax, **kwargs)


def _mark_x(t, row, col, decimal="."):
    """Return the x of the decimal mark (or of the end of the units), in px."""
    text = t.backend.cell(row, col).get_text()
    renderer = t.artist.get_figure().canvas.get_renderer()
    content = text.get_text()
    head = content.split(decimal)[0] if decimal in content else content.rstrip(")*%")
    part = Text()
    part.update_from(text)
    part.set_figure(text.get_figure(root=True))
    part.set_text(content[len(head) :])
    width = part.get_window_extent(renderer).width if content[len(head) :] else 0
    return text.get_window_extent(renderer).x1 - width


@pytest.mark.parametrize(
    ("text", "decimal", "at"),
    [
        ("12.5", ".", 2),
        ("(0.051)", ".", 2),
        ("1,204", ".", 5),
        ("1.204,5", ",", 5),
        ("1.204", ",", 5),
        ("12%", ".", 2),
        ("3 of 4.5", ".", 6),
        ("\N{EN DASH}", ".", 1),
        ("end.", ".", 4),
        ("", ".", None),
        ("1.5\n2.5", ".", None),
        ("$1.5$", ".", None),
        ("1.5$^{a}$", ".", 1),
    ],
)
def test_split_at(text, decimal, at):
    assert split_at(text, decimal) == at


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
@pytest.mark.parametrize("dpi", [100, 300])
def test_decimal_marks_line_up(fig, backend, dpi):
    if backend == "blume":
        pytest.importorskip("blume")
    t = _table(fig, ["0.412***", "(0.051)", "12", "-3.5%"], backend=backend)
    assert t.body.align_decimals() is not None
    fig.set_dpi(dpi)
    fig.canvas.draw()
    marks = [_mark_x(t, row, 1) for row in range(1, 5)]
    np.testing.assert_allclose(marks, marks[0], atol=dpi / 100)
    # without the verb they do not
    t.body.set(ha="left")
    fig.canvas.draw()
    assert np.ptp([_mark_x(t, row, 1) for row in range(1, 5)]) > 5


def test_longest_tail_ends_at_the_padding(fig):
    t = _table(fig, ["1.5", "1.25"])
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    before = t.backend.cell(2, 1).get_text().get_window_extent(renderer).x1
    t.body.align_decimals()
    fig.canvas.draw()
    after = t.backend.cell(2, 1).get_text().get_window_extent(renderer).x1
    assert after == pytest.approx(before, abs=0.5)


def test_column_grows_to_fit_the_shifted_texts(fig):
    # integer part of one text, decimals of the other: wider than each of them
    ax = fig.add_axes((0, 0, 0.6, 1))
    data = pd.DataFrame({"x": ["123456789", "0.123456789"], "y": ["1", "2"]})
    t = mtk.table(data, ax=ax, fontsize=14)
    t.loc[:, "x"].align_decimals()
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for row in (1, 2):
        cell = t.backend.cell(row, 1)
        text = cell.get_text().get_window_extent(renderer)
        box = cell.get_window_extent(renderer)
        assert box.x0 <= text.x0
        assert text.x1 <= box.x1


def test_marks_line_up_with_the_auto_font_size(fig):
    data = pd.DataFrame({c: ["123456.5", "0.123456"] for c in "abcdefgh"})
    ax = fig.add_subplot()
    t = mtk.table(data, ax=ax)
    t.body.align_decimals()
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() < 10
    # measured at the drawn size, not scaled from the base size
    assert _mark_x(t, 1, 1) == pytest.approx(_mark_x(t, 2, 1), abs=0.01)
    text = t.backend.cell(1, 1).get_text().get_window_extent()
    # matplotlib 3.11 rounds the glyphs of a 4 pt font to whole pixels
    assert text.x0 >= t.backend.cell(1, 1).get_window_extent().x0 - 0.5


def test_a_new_text_and_a_second_call_are_followed(fig):
    t = _table(fig, ["1.5", "1.25", "7"])
    t.body.align_decimals()
    t.iloc[0, 0].set(text="1.5000")
    fig.canvas.draw()
    assert _mark_x(t, 1, 1) == pytest.approx(_mark_x(t, 2, 1), abs=1)
    # the first two rows alone: the third keeps its own group
    t.iloc[:2, 0].align_decimals(decimal=".")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    box = t.backend.cell(3, 1).get_window_extent(renderer)
    end = t.backend.cell(3, 1).get_text().get_window_extent(renderer).x1
    assert end == pytest.approx(box.x1 - 0.1 * box.width, abs=1)


# --------------------------------------------------------------------------------------
# color("auto")


def _color(t, row, col):
    return to_hex(t.backend.cell(row, col).get_text().get_color())


def test_auto_color_follows_the_fill(fig):
    t = _table(fig, [1.0, 2.0, 3.0])
    t.iloc[0, 0].set(facecolor="navy")
    t.iloc[1, 0].set(facecolor="#ffffcc")
    t.iloc[2, 0].shade(facecolor="black")
    assert t.body.color("auto").positions == t.body.positions
    assert [_color(t, row, 1) for row in (1, 2, 3)] == ["#ffffff", "#000000", "#ffffff"]


def test_auto_color_on_a_heat_and_a_transparent_shade(fig):
    t = _table(fig, [0.0, 1.0])
    t.body.heat("Greys").color("auto")
    assert [_color(t, row, 1) for row in (1, 2)] == ["#000000", "#ffffff"]
    # black at 10 % over white is light
    t.iloc[1, 0].set(facecolor="white")
    t.layers["heat"][-1].remove()
    t.body.shade(facecolor="black", alpha=0.1).color("auto")
    assert _color(t, 2, 1) == "#000000"


def test_auto_color_ignores_layers_above_and_beside_the_text(fig):
    t = _table(fig, [1.0, 2.0])
    t.iloc[0, 0].outline(facecolor="black", zorder=5)
    left_edge = plt.Rectangle((0, 0), 0.2, 1)
    mtk.PatchLayer(t.iloc[1, 0], left_edge, facecolor="black")
    t.body.color("auto")
    assert [_color(t, row, 1) for row in (1, 2)] == ["#000000", "#000000"]


def test_auto_color_in_a_dark_style(fig):
    with plt.style.context("dark_background"):
        fig.set_facecolor("black")
        t = _table(fig, [1.0, 2.0])
        t.body.set(facecolor="none")
        t.iloc[1, 0].set(facecolor="yellow")
        t.body.color("auto")
        assert [_color(t, row, 1) for row in (1, 2)] == ["#ffffff", "#000000"]


# --------------------------------------------------------------------------------------
# texts under a span


def _svg(fig):
    buffer = io.StringIO()
    with plt.rc_context({"svg.fonttype": "none"}):
        fig.savefig(buffer, format="svg")
    return buffer.getvalue()


def test_covered_texts_are_not_in_the_file(fig):
    ax = fig.add_subplot()
    data = pd.DataFrame({"a": ["secret1"], "b": ["secret2"], "c": ["shown"]})
    t = mtk.table(data, ax=ax, fontsize=10)
    assert "secret2" in _svg(fig)
    t.iloc[0, :2].span("joined")
    svg = _svg(fig)
    assert "secret1" not in svg
    assert "secret2" not in svg
    assert "joined" in svg
    assert "shown" in svg
    assert t.iloc[0, :].texts == ["secret1", "secret2", "shown"]
    # a removed span gives them back
    t.layers["span"][-1].remove()
    assert "secret2" in _svg(fig)


def test_a_transparent_span_keeps_the_texts(fig):
    t = _table(fig, ["under"])
    t.body.span("over", facecolor="none")
    assert "under" in _svg(fig)


def test_a_covered_text_keeps_its_room(fig):
    ax = fig.add_subplot()
    data = pd.DataFrame({"a": ["a very long text in a cell"], "b": ["x"], "c": ["y"]})
    t = mtk.table(data, ax=ax, fontsize=14)
    fig.canvas.draw()
    before = t.backend.cell(1, 1).get_window_extent().width
    t.iloc[0, :2].span("s")
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_window_extent().width == before


@pytest.mark.parametrize("header", [mtk.booktabs, mtk.boxed])
def test_a_label_over_several_cells_is_covered_only_as_a_whole(fig, header):
    ax = fig.add_subplot()
    columns = pd.MultiIndex.from_product([["Upper"], ["p", "q"]])
    data = pd.DataFrame([[1, 2]], columns=columns)
    t = mtk.table(data, ax=ax, header=header, fontsize=10)
    t.cells[0, 1].span("half")
    assert "Upper" in _svg(fig)
    t.cells[0, 1:3].span("whole")
    assert "Upper" not in _svg(fig)


# --------------------------------------------------------------------------------------
# body, outline colour, years


def test_body_selects_the_body_cells(fig):
    ax = fig.add_subplot()
    index = pd.MultiIndex.from_tuples([("G", "a"), ("G", "b")])
    data = pd.DataFrame({"x": [1, 2], "y": [3, 4]}, index=index)
    t = mtk.table(data, ax=ax, rows=mtk.title_rows, empty_cols=[1])
    assert t.body.values == [1, 3, 2, 4]
    assert t.body.positions == t.loc[:, :].positions


@pytest.mark.parametrize("kind", ["box", "round"])
def test_outline_color_is_the_edge_colour(fig, kind):
    t = _table(fig, [1.0])
    t.body.outline(kind, color="red")
    patch = t.layers["outline"][-1].artist
    assert to_hex(patch.get_edgecolor()) == "#ff0000"
    assert not patch.get_fill()
    t.body.outline(kind, color="red", facecolor="blue")
    patch = t.layers["outline"][-1].artist
    assert to_hex(patch.get_facecolor()) == "#0000ff"
    assert patch.get_fill()


@pytest.mark.parametrize(
    ("values", "texts"),
    [
        ([1999, 2024], ["1999", "2024"]),
        ([1999.0, np.nan], ["1999", "\N{EN DASH}"]),
        ([1999, 3024], ["1,999", "3,024"]),
        ([1999.5, 2000.0], ["1,999.5", "2,000.0"]),
        ([1899, 2000], ["1,899", "2,000"]),
    ],
)
def test_report_theme_writes_years_without_separator(fig, values, texts):
    t = _table(fig, values, theme="report")
    assert t.body.texts == texts


def test_url_of_a_cell_text_is_a_link_in_svg(fig):
    t = _table(fig, [1.0])
    t.body.set(url="https://example.org/a")
    assert 'href="https://example.org/a"' in _svg(fig)
