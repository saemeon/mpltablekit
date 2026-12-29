"""Rotated texts, texts that wrap at the column width, and texts cut with an ellipsis.

Figures are 6 x 4 in at 100 dpi with an axes that fills the figure, font size 10:
one em is 10 pt, 13.9 px.
"""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablekit as mtk

matplotlib.use("Agg")

EM = 10 * 100 / 72
LONG = "opened in spring and grew every month since then"
DATA = pd.DataFrame(
    {"A long column label": [1.5, 2.0], "Note": [LONG, "closed"]},
    index=["one", "two"],
)
BACKENDS = ["matplotlib", "blume"]


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


def draw(style=None, data=DATA, dpi=100, **kwargs):
    if kwargs.get("backend") == "blume":
        pytest.importorskip("blume")
    fig = plt.figure(figsize=(6, 4), dpi=dpi)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    kwargs.setdefault("fontsize", 10)
    t = mtk.table(data, ax=ax, **kwargs)
    if style is not None:
        style(t)
    fig.canvas.draw()
    return t


def lines(text):
    return text._get_wrapped_text().split("\n")


def boxes(t, row, col):
    """Return the drawn box of a cell and of its text, in pixels."""
    renderer = t.artist.get_figure().canvas.get_renderer()
    cell = t.backend.cell(row, col)
    return (
        cell.get_window_extent(renderer),
        cell.get_text().get_window_extent(renderer),
    )


def inside(cell, text, tol=0.5):
    return (
        text.x0 >= cell.x0 - tol
        and text.x1 <= cell.x1 + tol
        and text.y0 >= cell.y0 - tol
        and text.y1 <= cell.y1 + tol
    )


# rotation


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("rotation", [90, 270, 45, "vertical"])
@pytest.mark.parametrize("va", ["center", "top", "bottom"])
def test_a_row_grows_to_fit_a_rotated_header(backend, rotation, va):
    t = draw(lambda t: t.header[:].set(rotation=rotation, va=va), backend=backend)
    cell, text = boxes(t, 0, 1)
    assert inside(cell, text)
    assert cell.height > 3 * 1.2 * EM
    # the other rows keep the base height of 1.2 em
    assert t._sizes.rows_pt[1:] == pytest.approx([12, 12])


def test_a_rotated_text_is_centred_or_keeps_the_padding():
    t = draw(lambda t: t.header[:].set(rotation=90))
    cell, text = boxes(t, 0, 2)
    assert (text.y0 + text.y1) / 2 == pytest.approx((cell.y0 + cell.y1) / 2, abs=0.6)
    t = draw(lambda t: t.header[:].set(rotation=90, va="bottom"))
    for col in (1, 2):
        cell, text = boxes(t, 0, col)
        assert text.y0 - cell.y0 == pytest.approx(0.25 * EM, abs=0.6)


def test_a_rotated_header_needs_less_width():
    def widths(t):
        return t._sizes.cols_px[1]

    data = DATA.rename(columns={"A long column label": "A long column label " * 3})
    level = widths(draw(data=data))
    turned = widths(draw(lambda t: t.header[:].set(rotation=90), data=data))
    assert turned < level


@pytest.mark.parametrize("backend", BACKENDS)
def test_body_rows_and_labels_rotate_too(backend):
    def style(t):
        t.loc["one"].set(rotation=90)
        t.labels["two"].set(rotation=90)

    t = draw(style, backend=backend)
    for row, col in ((1, 2), (2, 0)):
        assert inside(*boxes(t, row, col))


def test_a_rotated_spanning_label_grows_its_row():
    columns = pd.MultiIndex.from_product([["A group of columns"], ["x", "y"]])
    data = pd.DataFrame([[1, 2]], columns=columns)
    t = draw(lambda t: t.header[0, :].set(rotation=90), data=data, header=mtk.booktabs)
    assert t._sizes.rows_pt[0] > 3 * 12


# wrapping


@pytest.mark.parametrize("backend", BACKENDS)
def test_wrap_breaks_at_the_column_width_and_grows_the_row(backend):
    t = draw(lambda t: t.loc[:, "Note"].set(wrap=True, width=12), backend=backend)
    text = t.backend.cell(1, 2).get_text()
    assert len(lines(text)) >= 3
    assert " ".join(lines(text)) == LONG
    assert inside(*boxes(t, 1, 2))
    # the string of the cell stays, and the short row keeps its height
    assert t.loc["one", "Note"].text == LONG
    assert t._sizes.rows_pt[2] == pytest.approx(12)


def test_wrap_follows_the_axes_width_and_not_the_dpi():
    counts = {}
    for width in (3, 6):
        for dpi in (100, 200):
            fig = plt.figure(figsize=(width, 4), dpi=dpi)
            ax = fig.add_axes((0, 0, 1, 1))
            t = mtk.table(DATA[["Note"]], ax=ax, fontsize=10)
            t.loc[:, "Note"].set(wrap=True)
            fig.canvas.draw()
            counts[width, dpi] = len(lines(t.backend.cell(1, 1).get_text()))
    assert counts[3, 100] == counts[3, 200] > counts[6, 100] == counts[6, 200]


def test_wrap_wraps_again_when_the_figure_changes_size():
    t = draw(lambda t: t.loc[:, "Note"].set(wrap=True))
    text, fig = t.backend.cell(1, 2).get_text(), t.artist.get_figure()
    before = len(lines(text))
    fig.set_size_inches(3.5, 4)
    fig.canvas.draw()
    assert len(lines(text)) > before


def test_a_wrapped_label_column_shares_the_width():
    data = pd.DataFrame({"a": [1, 2], "b": [3, 4]}, index=[LONG, "two"])
    t = draw(lambda t: t.labels[:].set(wrap=True), data=data)
    assert len(lines(t.backend.cell(1, 0).get_text())) > 1
    assert t._sizes.cols_px[0] == pytest.approx(200)  # 600 px in three columns


def test_wrap_with_a_bbox_uses_the_scaled_width():
    # the two set widths fill half the box, so both columns double
    data = DATA[["Note"]]

    def style(t):
        t.labels[:].set(width=10.8)
        t.loc[:, "Note"].set(width=10.8, wrap=True)

    t = draw(style, data=data, bbox=(0, 0, 1, 1))
    text = t.backend.cell(1, 1).get_text()
    assert text.wrap_width == pytest.approx(300 * 0.8, abs=1)  # PAD 0.1 at each side


def test_wrap_does_not_break_mathtext_and_keeps_line_breaks():
    data = pd.DataFrame({"x": ["aa $b + c + d + e$ ff\ngg", r"5 \$ and 6 $ more"]})
    t = draw(lambda t: t.loc[:, "x"].set(wrap=True, width=3), data=data)
    first, second = (lines(t.backend.cell(r, 1).get_text()) for r in (1, 2))
    assert first == ["aa", "$b + c + d + e$", "ff", "gg"]
    assert "more" in second[-1]


def test_a_title_row_wraps_at_the_table_width():
    t = draw(data=DATA.replace(LONG, "open"))
    t.rows["one"].insert_title_row(" ".join([LONG] * 4)).set(wrap=True)
    t.artist.get_figure().canvas.draw()
    assert t._sizes.rows_pt[1] > 2 * 12
    text = t._span_texts[1, 0][0].text
    extent = text.get_window_extent()
    assert extent.x0 >= 0 and extent.x1 <= 600


def test_wrap_works_with_the_automatic_font_size():
    t = draw(lambda t: t.loc[:, "Note"].set(wrap=True), fontsize=None)
    assert inside(*boxes(t, 1, 2))
    assert t.backend.cell(1, 2).get_fontsize() == 10


# cutting


@pytest.mark.parametrize("backend", BACKENDS)
def test_max_lines_one_cuts_with_an_ellipsis(backend):
    t = draw(lambda t: t.loc[:, "Note"].set(max_lines=1, width=8), backend=backend)
    (shown,) = lines(t.backend.cell(1, 2).get_text())
    assert shown.endswith("\N{HORIZONTAL ELLIPSIS}")
    assert LONG.startswith(shown[:-1])
    # blume centres a text 1.5 px low at this size, and matplotlib 3.11 draws it
    # a fraction of a pixel higher
    assert inside(*boxes(t, 1, 2), tol=1)
    # a text that fits stays whole, and no row grows
    assert lines(t.backend.cell(2, 2).get_text()) == ["closed"]
    assert t._sizes.rows_pt == pytest.approx([12, 12, 12])


def test_max_lines_with_wrap():
    t = draw(lambda t: t.loc[:, "Note"].set(wrap=True, max_lines=2, width=8))
    shown = lines(t.backend.cell(1, 2).get_text())
    assert len(shown) == 2
    assert shown[1].endswith("\N{HORIZONTAL ELLIPSIS}")
    assert not shown[0].endswith("\N{HORIZONTAL ELLIPSIS}")


def test_a_cut_does_not_split_mathtext():
    data = pd.DataFrame({"x": ["aaaa $b + c + d + e + f$"]})
    t = draw(lambda t: t.loc[:, "x"].set(max_lines=1, width=6), data=data)
    assert lines(t.backend.cell(1, 1).get_text()) == ["aaaa\N{HORIZONTAL ELLIPSIS}"]


def test_a_cut_text_asks_for_no_width():
    data = pd.DataFrame({"x": ["y" * 300], "z": [1]})
    with_cut = draw(lambda t: t.loc[:, "x"].set(max_lines=1), data=data)
    assert with_cut._sizes.overflow is None
    assert draw(data=data)._sizes.overflow is not None


@pytest.mark.parametrize("value", [0, -1, 1.5, True, "2"])
def test_max_lines_refuses_other_values(value):
    t = draw()
    with pytest.raises(ValueError, match="max_lines"):
        t.body.set(max_lines=value)


def test_wrap_false_and_max_lines_none_restore_the_text():
    t = draw(lambda t: t.loc[:, "Note"].set(wrap=True, max_lines=1, width=8))
    t.loc[:, "Note"].set(wrap=False, max_lines=None)
    t.artist.get_figure().canvas.draw()
    assert lines(t.backend.cell(1, 2).get_text()) == [LONG]


# the automatic font size with turned and wrapped texts


def _three_columns():
    # in equal shares of 1/3, "Good for children" would not fit at 10 pt
    data = pd.DataFrame(
        {
            "Length in km": [1, 2],
            "Highest point": [3, 4],
            "z": ["Good for children"] * 2,
        }
    )
    fig = plt.figure(figsize=(2.6, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    return fig, mtk.table(data, ax=ax)


def test_a_turned_header_keeps_the_automatic_font_size():
    fig, t = _three_columns()
    t.header[:].set(rotation=90)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() == 10


def test_a_turned_row_follows_a_font_that_shrank():
    fig, t = _three_columns()
    t.header[:].set(rotation=45)
    fig.canvas.draw()
    assert t.backend.cell(1, 1).get_fontsize() < 10
    highest = max(boxes(t, 0, col)[1].height for col in (1, 2, 3))
    cell, _ = boxes(t, 0, 1)
    # the text, plus less than one em of the base font for the padding
    assert highest < cell.height < highest + EM
    # a second draw gives the same sizes
    before = list(t._sizes.rows_pt)
    fig.canvas.draw()
    assert t._sizes.rows_pt == pytest.approx(before)
