"""`min_col_width` and `spare_width`: which columns get the width that is left over.

Figures are 4 x 3 in at 100 dpi with an axes that fills the figure: the box is
400 px wide. At a font size of 10, one em is 10 points. A label cell pads its
text by half an em at each side, a data cell by a tenth of its width.
"""

import io

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablekit as mtk

matplotlib.use("Agg")

BOX = 400
EM = 10 * 100 / 72  # pixels
LONG = "a remark of many words that is wider than the whole figure is at this size"
DATA = pd.DataFrame({"a": ["1", "2"], "b": ["33333", "4"]}, index=["one", "two"])
REMARK = DATA.assign(note=["some words here", "x"])


@pytest.fixture
def draw():
    figures = []

    def _draw(data=DATA, style=None, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        figures.append(fig)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        t = mtk.table(data, ax=ax, **{"fontsize": 10, **kwargs})
        if style is not None:
            style(t)
        fig.canvas.draw()
        return t

    yield _draw
    for fig in figures:
        plt.close(fig)


def _widths(t):
    return t.backend.sizes.cols_px


def _text(t, row, col):
    """Return the drawn width of a cell text, in pixels."""
    return t.artist[row, col].get_text().get_window_extent().width


def _wrap_note(t):
    t.loc[:, "note"].set(wrap=True)


def test_labels_take_the_rest_and_data_columns_fit_their_texts(draw):
    t = draw(spare_width="labels")
    label, a, b = _widths(t)
    assert a == pytest.approx(max(_text(t, r, 1) for r in range(3)) / 0.8, abs=0.01)
    assert b == pytest.approx(_text(t, 1, 2) / 0.8, abs=0.01)
    assert label == pytest.approx(BOX - a - b, abs=0.01)


def test_columns_is_the_default(draw):
    assert _widths(draw()) == _widths(draw(spare_width="columns"))
    _, a, b = _widths(draw())
    assert a == pytest.approx(b)


def test_min_col_width_widens_narrow_data_columns(draw):
    before = _widths(draw(spare_width="labels"))
    label, a, b = _widths(draw(spare_width="labels", min_col_width=3))
    assert before[1] < 3 * EM < before[2]
    assert a == pytest.approx(3 * EM)
    assert b == pytest.approx(before[2])


def test_min_col_width_changes_nothing_for_columns(draw):
    # the narrowest column already gets all the room there is
    data = DATA.assign(wide=["W" * 14, ""])
    assert _widths(draw(data, min_col_width=6)) == _widths(draw(data))


def test_min_col_width_takes_only_the_room_there_is(draw):
    data = pd.DataFrame({"a": ["1"], "b": ["2"]}, index=["one"])
    t = draw(data, spare_width="labels", min_col_width=100)
    label, a, b = _widths(t)
    assert label == pytest.approx(_text(t, 1, 0) + EM, abs=0.01)
    assert a + b == pytest.approx(BOX - label)
    assert t.backend.sizes.overflow is None


@pytest.mark.parametrize("spare_width", ["labels", "wrapped"])
def test_a_wrapped_text_stays_on_one_line_if_there_is_room(draw, spare_width):
    t = draw(REMARK, _wrap_note, spare_width=spare_width)
    note = _widths(t)[3]
    assert "\n" not in t.artist[1, 3].get_text()._get_wrapped_text()
    whole = _text(t, 1, 3) / 0.8
    if spare_width == "labels":
        assert note == pytest.approx(whole, abs=0.01)
    else:
        assert note > whole + 50
    assert sum(_widths(t)) == pytest.approx(BOX)


@pytest.mark.parametrize("spare_width", ["labels", "wrapped"])
def test_a_long_wrapped_text_gets_all_the_room_before_it_breaks(draw, spare_width):
    data = DATA.assign(note=[LONG, "x"])
    t = draw(data, _wrap_note, spare_width=spare_width)
    label, a, b, note = _widths(t)
    assert label == pytest.approx(_text(t, 1, 0) + EM, abs=0.01)
    assert note == pytest.approx(BOX - label - a - b)
    assert note > 200
    row, plain = t.backend.sizes.rows_px[1:]
    assert row > 1.5 * plain


def test_wrapped_columns_share_the_rest_in_equal_parts(draw):
    def wrap(t):
        t.loc[:, ["a", "note"]].set(wrap=True)

    narrow = _widths(draw(REMARK, wrap, spare_width="labels"))
    t = draw(REMARK, wrap, spare_width="wrapped")
    label, a, b, note = _widths(t)
    assert label == pytest.approx(_text(t, 1, 0) + EM, abs=0.01)
    assert b == pytest.approx(narrow[2])
    assert a - narrow[1] == pytest.approx(note - narrow[3])
    assert a > narrow[1] + 50


@pytest.mark.parametrize("header", [mtk.booktabs, mtk.HeaderStyle(span="blank")])
def test_a_spanning_label_widens_its_columns_only_if_they_are_too_narrow(draw, header):
    def widths(top):
        columns = pd.MultiIndex.from_tuples([(top, "a"), (top, "b"), ("z", "c")])
        data = pd.DataFrame([["1", "2", "3"]], columns=columns, index=["one"])
        return _widths(draw(data, header=header, spare_width="labels"))

    narrow, fits, wide = widths("i"), widths("iii"), widths("W" * 12)
    assert fits == pytest.approx(narrow)
    # both columns get the same part of what the label lacks; the third gets none
    assert wide[1] - narrow[1] == pytest.approx(wide[2] - narrow[2])
    assert wide[1] > narrow[1] + 20
    assert wide[3] == pytest.approx(narrow[3])


def test_an_empty_column_is_as_wide_as_the_average_data_column(draw):
    label, a, gap, b = _widths(draw(spare_width="labels", empty_cols=[1]))
    assert gap == pytest.approx((a + b) / 2)
    assert label + a + gap + b == pytest.approx(BOX)


def test_a_tight_table_keeps_a_part_of_its_empty_column(draw):
    """The empty column and the narrow data columns widen in the same proportion."""
    kwargs = {"spare_width": "labels", "empty_cols": [0]}
    _, gap, a, b = _widths(draw(min_col_width=20, **kwargs))
    _, _, a_text, b_text = _widths(draw(**kwargs))
    part = gap / (20 * EM)
    assert 0.2 < part < 0.6
    assert a == pytest.approx(a_text + part * (20 * EM - a_text))
    assert b == pytest.approx(b_text + part * (20 * EM - b_text))


def test_a_set_width_stays(draw):
    t = draw(style=lambda t: t.loc[:, "a"].set(width=8), spare_width="labels")
    assert _widths(t)[1] == pytest.approx(8 * EM)
    assert sum(_widths(t)) == pytest.approx(BOX)


def test_labels_of_a_set_width_leave_the_rest_free(draw):
    label, a, b = _widths(draw(spare_width="labels", label_width=6))
    assert label == pytest.approx(6 * EM)
    assert [a, b] == pytest.approx(_widths(draw(spare_width="labels"))[1:])


def test_wrapped_without_a_wrapped_text_is_columns(draw):
    assert _widths(draw(spare_width="wrapped")) == _widths(draw())


@pytest.mark.parametrize("wrap", [True, False])
def test_the_first_of_a_list_that_the_table_has_counts(draw, wrap):
    def widths(spare_width):
        style = _wrap_note if wrap else None
        return _widths(draw(REMARK, style, spare_width=spare_width))

    assert widths("wrapped") != widths("labels")
    expected = "wrapped" if wrap else "labels"
    assert widths(["wrapped", "labels"]) == widths(expected)
    assert widths(["labels", "wrapped"]) == widths("labels")
    assert widths(["columns", "labels"]) == widths("columns")


def test_a_list_follows_a_text_that_wraps_later(draw):
    t = draw(REMARK, spare_width=["wrapped", "labels"])
    before = _widths(t)
    _wrap_note(t)
    t.artist.get_figure().canvas.draw()
    assert _widths(t)[0] < before[0] - 50
    assert _widths(t)[3] > before[3] + 50


@pytest.mark.parametrize("spare_width", ["labels", "wrapped"])
def test_a_table_that_does_not_fit_warns(draw, spare_width):
    t = draw(DATA.assign(note=["W" * 60, "x"]), _wrap_note, spare_width=spare_width)
    with pytest.warns(UserWarning, match="does not fit its box.*'note'"):
        t.artist.get_figure().savefig(io.BytesIO())


def test_the_automatic_font_size_shrinks_only_if_the_texts_do_not_fit(draw):
    t = draw(spare_width="labels", fontsize=None)
    assert t.artist[1, 1].get_text().get_fontsize() == 10
    assert sum(_widths(t)) == pytest.approx(BOX)
    t = draw(DATA.assign(note=[LONG, "x"]), spare_width="labels", fontsize=None)
    assert t.artist[1, 1].get_text().get_fontsize() < 10
    assert sum(_widths(t)) == pytest.approx(BOX)


def test_an_inserted_row_keeps_the_settings(draw):
    def insert(t):
        t.rows["two"].insert_title_row("Title")

    kwargs = {"spare_width": "labels", "min_col_width": 4}
    inserted = _widths(draw(style=insert, **kwargs))
    assert inserted == pytest.approx(_widths(draw(**kwargs)))


def test_blume_tables_take_them_too(draw):
    pytest.importorskip("blume")
    t = draw(spare_width="labels", min_col_width=3, backend="blume")
    label, a, b = _widths(t)
    assert a == pytest.approx(3 * EM)
    assert label == pytest.approx(BOX - a - b)
    assert label > 200


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"spare_width": "rows"}, "spare_width 'rows'"),
        ({"spare_width": ["labels", "rows"]}, "'rows'"),
        ({"spare_width": []}, "spare_width"),
        ({"min_col_width": -1}, "-1"),
    ],
)
def test_other_values_are_refused(kwargs, match):
    with pytest.raises(ValueError, match=match):
        mtk.table(DATA, **kwargs)
