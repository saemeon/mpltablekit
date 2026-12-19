"""Row structure verbs: `indent`, `insert_title_row` and `insert_empty_row`.

The figure is 4 x 3 in at 100 dpi with an axes that fills it, and the table
fills the axes, so the table is 400 x 300 px. The font is 10 pt: one em is
10 / 72 * 100 = 13.89 px. The frame has the rows a, b, c, d and one column, so
the drawn rows are header, a, b, c, d: drawn row 3 is c.
"""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

DATA = pd.DataFrame({"v": [1.0, 2.0, 3.0, 4.0]}, index=list("abcd"))
EM = 10 / 72 * 100


@pytest.fixture(params=["matplotlib", "blume"])
def draw(request):
    if request.param == "blume":
        pytest.importorskip(
            "blume", reason="blume is not installed (uv sync --group doc)"
        )
    figures = []

    def _draw(data=DATA, **kwargs):
        fig = plt.figure(figsize=(4, 3), dpi=100)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.axis("off")
        kwargs.setdefault("bbox", (0, 0, 1, 1))
        t = mtl.table(
            data, ax=ax, fontsize=10, edges="open", backend=request.param, **kwargs
        )
        figures.append(fig)
        return t, fig, ax

    yield _draw
    for fig in figures:
        plt.close(fig)


def _label_x(t, fig, key):
    """Left edge of the label text of a row, in pixels."""
    fig.canvas.draw()
    row = t.rows[key].rows[0]
    text = t.backend.cell(row, 0).get_text()
    return text.get_window_extent().x0


def _regions(t):
    return [track.region.value for track in t.spec.drawn_rows]


def _title_texts(ax):
    return [a for a in ax.get_children() if a.get_gid() == "mtl-title-text"]


# --- indent ---------------------------------------------------------------------


def test_indent_changes_the_levels_of_the_selected_rows(draw):
    t, _, _ = draw()
    selection = t.rows[["b", "c"]]
    assert selection.indent() is selection
    assert t.spec.rows.levels == [0, 1, 1, 0]
    # body cells count as their rows; steps add up
    t.loc["c", "v"].indent(2)
    assert t.spec.rows.levels == [0, 1, 3, 0]


def test_indent_is_relative_and_clamped_at_zero(draw):
    t, _, _ = draw()
    t.rows[["b", "c"]].indent(2)
    t.rows["b"].indent(-1)
    t.rows["c"].indent(-5)
    assert t.spec.rows.levels == [0, 1, 0, 0]


@pytest.mark.parametrize(
    ("rows", "step_em"),
    [(None, 1.0), (mtl.indented_rows, 1.0), (mtl.RowStyle(indent=2.0), 2.0)],
)
def test_indent_shifts_the_label_by_the_step_of_the_row_style(draw, rows, step_em):
    # every label is "x", so only the indent moves a text; rows by position
    data = pd.DataFrame({"v": [1.0, 2.0, 3.0]}, index=["x", "x", "x"])
    t, fig, _ = draw(data, rows=rows)
    t.iloc[1].indent()
    t.iloc[2].indent(3)
    fig.canvas.draw()
    x = [t.backend.cell(row, 0).get_text().get_window_extent().x0 for row in (1, 2, 3)]
    assert x[1] - x[0] == pytest.approx(step_em * EM, abs=0.01)
    assert x[2] - x[0] == pytest.approx(3 * step_em * EM, abs=0.01)
    t.iloc[2].indent(-3)
    fig.canvas.draw()
    back = t.backend.cell(3, 0).get_text().get_window_extent().x0
    assert back == pytest.approx(x[0], abs=0.01)


def test_label_column_fits_the_indented_labels_at_the_next_draw(draw):
    data = pd.DataFrame({"v": [1.0, 2.0]}, index=["x", "x"])
    t, fig, _ = draw(data, rows=mtl.indented_rows)
    fig.canvas.draw()
    before = t.backend.sizes.cols_px[0]
    t.iloc[1].indent(2)
    fig.canvas.draw()
    assert t.backend.sizes.cols_px[0] == pytest.approx(before + 2 * EM, abs=0.01)


def test_indent_without_a_row_style_aligns_the_labels_left(draw):
    t, fig, _ = draw()
    t.rows["b"].indent()
    assert _label_x(t, fig, "b") - _label_x(t, fig, "a") == pytest.approx(EM, abs=0.6)
    ha = t.backend.cell(1, 0).get_text().get_horizontalalignment()
    assert ha == "left"


def test_a_row_above_a_deeper_row_becomes_a_parent(draw):
    t, _, _ = draw(rows=mtl.RowStyle(parent_bold=True))
    t.rows[["b", "c"]].indent()
    assert t.spec.rows.parents == [True, False, False, False]
    weights = [t.backend.cell(r, 0).get_text().get_fontweight() for r in (1, 2, 3, 4)]
    assert weights == ["bold", "normal", "normal", "normal"]
    # c one step deeper: b is a parent too
    t.rows["c"].indent()
    assert t.spec.rows.parents == [True, True, False, False]
    # all back: no parent is left, and no label stays bold
    t.rows["b"].indent(-1)
    t.rows["c"].indent(-2)
    assert t.spec.rows.parents == [False, False, False, False]
    assert t.backend.cell(1, 0).get_text().get_fontweight() == "normal"
    assert t.backend.cell(2, 0).get_text().get_fontweight() == "normal"


def test_indent_keeps_the_parents_of_a_multiindex(draw):
    index = pd.MultiIndex.from_tuples([("P", None), ("P", "a"), ("Q", None)])
    data = pd.DataFrame({"v": [1.0, 2.0, 3.0]}, index=index)
    t, _, _ = draw(data, rows=mtl.indented_rows)
    assert t.spec.rows.levels == [0, 1, 0]
    t.rows[[("Q", None)]].indent()
    assert t.spec.rows.levels == [0, 1, 1]
    assert t.spec.rows.parents == [True, False, False]


def test_indent_works_after_styling_and_keeps_selections_valid(draw):
    t, fig, _ = draw()
    selection = t.rows["b"]
    selection.bold().shade()
    selection.indent()
    selection.set(color="C3")
    fig.canvas.draw()
    assert t.spec.rows.levels == [0, 1, 0, 0]


def test_indent_does_not_count_as_styling(draw):
    t, _, _ = draw(rows=mtl.RowStyle(parent_bold=True))
    t.rows[["b", "c"]].indent()
    title = t.rows["a"].insert_title_row("G")
    assert title.rows == [1]
    # the levels and the parent look live through the new grid
    assert t.spec.rows.levels == [0, 1, 1, 0]
    assert t.backend.cell(2, 0).get_text().get_fontweight() == "bold"


def test_indent_refuses_other_cells_and_arguments(draw):
    t, _, _ = draw()
    with pytest.raises(ValueError, match="no cell of a data row"):
        t.header[0, :].indent()
    with pytest.raises(TypeError, match="whole number"):
        t.rows["a"].indent(0.5)
    with pytest.raises(TypeError, match="per"):
        t.rows["a"].indent(per="cell")
    # an empty selection changes nothing
    t.rows[[False] * 4].indent()
    assert t.spec.rows.levels == [0, 0, 0, 0]


# --- insert_title_row -----------------------------------------------------------


def test_insert_title_row_above_the_first_selected_row(draw):
    t, _, _ = draw()
    title = t.rows[["d", "c"]].insert_title_row("G")
    assert _regions(t) == ["header", "body", "body", "title", "body", "body"]
    assert title.rows == [3]
    assert title.cols == [0, 1]
    assert title.texts == ["G", "G"]
    assert t.titles["G"].positions == title.positions
    assert t.spec.title_labels == ("G",)


def test_insert_title_row_below_the_last_selected_row(draw):
    t, _, _ = draw()
    title = t.rows[["a", "b"]].insert_title_row("G", where="below")
    assert _regions(t) == ["header", "body", "body", "title", "body", "body"]
    assert title.rows == [3]


def test_two_titles_and_a_title_above_a_title(draw):
    t, _, _ = draw()
    t.rows["a"].insert_title_row("Revenue")
    costs = t.rows["c"].insert_title_row("Costs")
    assert _regions(t) == ["header", "title", "body", "body", "title", "body", "body"]
    assert t.spec.title_labels == ("Revenue", "Costs")
    assert t.titles["Revenue"].rows == [1]
    assert costs.rows == [4]
    # above the title "Costs": both stand above c, the new one first
    part = t.titles["Costs"].insert_title_row("Part 2")
    assert part.rows == [4]
    assert t.spec.title_labels == ("Revenue", "Part 2", "Costs")
    assert t.titles["Costs"].rows == [5]
    # above the row c again: the new title stands next to its row
    last = t.rows["c"].insert_title_row("Part 3")
    assert last.rows == [6]
    assert t.spec.title_labels == ("Revenue", "Part 2", "Costs", "Part 3")


@pytest.mark.parametrize(
    ("rows", "weight", "color"),
    [
        (None, "bold", "black"),
        (mtl.title_rows, "bold", "black"),
        # an inserted title is bold in every row style (owner, 2026-12-19)
        (mtl.indented_rows, "bold", "black"),
        # unless the style sets the weight itself
        (mtl.RowStyle(title_props={"fontweight": "normal"}), "normal", "black"),
        (
            mtl.RowStyle(title_props={"color": "red", "fontweight": "bold"}),
            "bold",
            "red",
        ),
    ],
)
def test_title_look_follows_the_row_style(draw, rows, weight, color):
    t, _, ax = draw(rows=rows)
    t.rows["c"].insert_title_row("G")
    (text,) = _title_texts(ax)
    assert text.get_text() == "G"
    assert text.get_fontweight() == weight
    assert text.get_color() == color
    assert text.get_horizontalalignment() == "left"
    # the title is drawn once: no cell of its row holds the text
    assert t.backend.cell(3, 0).get_text().get_text() == ""


def test_title_without_a_row_style_is_drawn_once_under_a_header_style(draw):
    t, _, ax = draw(header=mtl.booktabs)
    t.rows["c"].insert_title_row("G")
    (text,) = _title_texts(ax)
    assert text.get_fontweight() == "bold"
    assert t.backend.cell(3, 0).get_text().get_text() == ""


def test_keys_and_data_do_not_shift_but_cells_do(draw):
    t, _, _ = draw()
    assert t.cells[3, 1].value == 3.0
    data = t.data
    t.rows["c"].insert_title_row("G")
    assert t.data is data
    assert t.loc["c", "v"].value == 3.0
    assert t.iloc[2, 0].value == 3.0
    assert t.loc["c", "v"].positions == ((4, 1),)
    # drawn row 3 is the title now
    assert t.cells[3, 1].value == "G"
    assert t.cells[4, 1].value == 3.0


def test_title_below_the_last_row_raises(draw):
    t, _, _ = draw()
    with pytest.raises(ValueError, match="below the last row"):
        t.rows["d"].insert_title_row("G", where="below")
    assert _regions(t) == ["header", "body", "body", "body", "body"]


def test_insert_refuses_other_rows_and_arguments(draw):
    t, _, _ = draw()
    with pytest.raises(ValueError, match="header row"):
        t.header[0, :].insert_title_row("G")
    with pytest.raises(ValueError, match="where"):
        t.rows["a"].insert_title_row("G", where="left")
    with pytest.raises(ValueError, match="holds no cell"):
        t.rows[[False] * 4].insert_empty_row()
    with pytest.raises(TypeError, match="per"):
        t.rows["a"].insert_title_row("G", per="cell")
    with pytest.raises(ValueError, match="above 0"):
        t.rows["a"].insert_empty_row(height=0)
    empty = t.rows["b"].insert_empty_row()
    with pytest.raises(ValueError, match="empty row"):
        empty.insert_title_row("G")


# --- insert_empty_row -----------------------------------------------------------


def test_insert_empty_row_with_a_height(draw):
    t, fig, _ = draw()
    empty = t.rows["c"].insert_empty_row(height=2.0)
    assert _regions(t) == ["header", "body", "body", "empty", "body", "body"]
    assert empty.rows == [3]
    assert empty.texts == ["", ""]
    fig.canvas.draw()
    # 5 rows of one unit and one of two fill 300 px
    assert empty.get_window_extent().height == pytest.approx(300 * 2 / 7, abs=0.01)
    assert t.cells[2, :].get_window_extent().height == pytest.approx(300 / 7, abs=0.01)


def test_empty_rows_keep_their_heights_through_later_inserts(draw):
    t, fig, _ = draw(header=mtl.HeaderStyle(space_below=1))
    # drawn: header, space of the header style, a, b, c, d
    first = t.rows["a"].insert_empty_row(height=2.0)
    assert first.rows == [2]
    second = t.rows["d"].insert_empty_row("below", height=3.0)
    assert second.rows == [7]
    t.rows["c"].insert_title_row("G")
    assert _regions(t) == [
        "header", "empty", "empty", "body", "body", "title", "body", "body", "empty",
    ]  # fmt: skip
    fig.canvas.draw()
    unit = 300 / (7 + 2.0 + 3.0)
    heights = [t.cells[r, :].get_window_extent().height for r in (1, 2, 8)]
    assert heights == pytest.approx([unit, 2 * unit, 3 * unit], abs=0.01)


def test_an_inserted_empty_row_has_no_key_and_keeps_the_keyed_ones(draw):
    data = pd.DataFrame(
        {"v": [1.0, 2.0, None]}, index=["a", "b", "_chart"], dtype=object
    )
    t, _, _ = draw(data)
    # drawn: header, a, b, _chart
    empty = t.rows["a"].insert_empty_row()
    assert empty.rows == [1]
    assert t.rows["_chart"].rows == [4]
    below = t.rows["b"].insert_empty_row("below")
    assert below.rows == [4]
    assert t.rows["_chart"].rows == [5]


def test_a_keyed_empty_row_is_reached_by_its_key(draw):
    t, _, _ = draw()
    chart = t.iloc[-1].insert_empty_row("below", height=2.5, key="_chart")
    # drawn: header, a, b, c, d, _chart; the data column is drawn column 1
    assert chart.rows == [5]
    assert t.rows["_chart"].rows == [5]
    assert list(t.loc["_chart"].positions) == [(5, 1)]
    assert list(t.loc["_chart", "v"].positions) == [(5, 1)]
    assert t.rows[["_chart", "a"]].rows == [1, 5]


def test_keys_of_empty_rows_survive_later_inserts(draw):
    t, fig, _ = draw()
    gap = t.rows["b"].insert_empty_row(height=2.0, key="_gap")
    # drawn: header, a, _gap, b, c, d
    assert gap.rows == [2]
    t.rows["a"].insert_empty_row()
    t.rows["c"].insert_title_row("G")
    t.rows["d"].insert_empty_row("below", key="_chart")
    # drawn: header, empty, a, _gap, b, G, c, d, _chart
    assert t.rows["_gap"].rows == [3]
    assert t.rows["_chart"].rows == [8]
    assert t.rows["c"].rows == [6]
    fig.canvas.draw()
    # 8 rows of one unit and _gap of two fill 300 px
    assert t.rows["_gap"].get_window_extent().height == pytest.approx(60, abs=0.01)


def test_keys_of_empty_rows_under_the_space_of_a_header_style(draw):
    t, _, _ = draw(header=mtl.HeaderStyle(space_below=1))
    t.rows["b"].insert_empty_row(key="_gap")
    # drawn: header, space of the header style, a, _gap, b, c, d
    assert t.rows["_gap"].rows == [3]
    t.rows["a"].insert_empty_row()
    # drawn: header, space, empty, a, _gap, b, c, d
    assert t.rows["_gap"].rows == [4]


def test_keyed_inserts_keep_the_keys_of_the_index(draw):
    data = pd.DataFrame(
        {"v": [1.0, 2.0, None]}, index=["a", "b", "_chart"], dtype=object
    )
    t, _, _ = draw(data)
    gap = t.rows["b"].insert_empty_row(key="_gap")
    # drawn: header, a, _gap, b, _chart
    assert gap.rows == [2]
    assert t.rows["_gap"].rows == [2]
    assert t.rows["_chart"].rows == [4]


def test_a_tuple_key_on_a_multiindex(draw):
    index = pd.MultiIndex.from_tuples([("Q", "b"), ("R", "c"), ("R", "d")])
    data = pd.DataFrame({"v": [1.0, 2.0, 3.0]}, index=index)
    t, _, _ = draw(data, rows=mtl.title_rows)
    # drawn: header, Q, b, R, c, d, then the new row
    chart = t.rows[[("R", "d")]].insert_empty_row("below", key=("_chart", ""))
    assert chart.rows == [6]
    assert t.rows[("_chart", "")].rows == [6]
    assert t.rows[[("R", "c")]].rows == [4]


def test_a_key_that_is_taken_raises(draw):
    t, _, _ = draw()
    t.rows["a"].insert_empty_row(key="_gap")
    for key in ("b", "_gap"):
        with pytest.raises(ValueError, match="already"):
            t.rows["c"].insert_empty_row(key=key)
    with pytest.raises(TypeError, match="key"):
        t.rows["c"].insert_empty_row(key=["_x"])
    # the failed calls left the grid as it was: header, _gap, a, b, c, d
    assert _regions(t) == ["header", "empty", "body", "body", "body", "body"]
    index = pd.MultiIndex.from_tuples([("Q", "b"), ("R", "c")])
    t2, _, _ = draw(pd.DataFrame({"v": [1.0, 2.0]}, index=index), rows=mtl.title_rows)
    # "R" reaches the rows of R as a partial key
    with pytest.raises(ValueError, match="already"):
        t2.rows[[("R", "c")]].insert_empty_row(key="R")


def test_an_empty_row_without_a_key_has_none(draw):
    t, _, _ = draw()
    t.rows["a"].insert_empty_row(key=None)
    assert t.spec._empty_keys.empty
    assert t.spec.rows.empty_index is None or len(t.spec.rows.empty_index) == 0


# --- structure first ------------------------------------------------------------


@pytest.mark.parametrize(
    "style",
    [
        lambda t: t.rows["a"].set(color="C3"),
        lambda t: t.rows["a"].bold(),
        lambda t: t.loc[:, "v"].shade(),
        lambda t: t.rows["a"].rule("below"),
        lambda t: t.loc["a", "v"].add_footnote("note"),
    ],
)
@pytest.mark.parametrize("verb", ["insert_title_row", "insert_empty_row"])
def test_insert_after_styling_raises(draw, style, verb):
    t, _, _ = draw()
    style(t)
    args = ("G",) if verb == "insert_title_row" else ()
    with pytest.raises(RuntimeError, match="insert rows before you style the table"):
        getattr(t.rows["c"], verb)(*args)
    assert _regions(t) == ["header", "body", "body", "body", "body"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"theme": "report"},
        {"header": mtl.booktabs, "rows": mtl.title_rows},
        {
            "header": mtl.grouped,
            "rows": mtl.RowStyle(parent_bold=True),
            "label_width": 6,
        },
        {"formats": {"v": "{:.2f}"}, "na_rep": "-"},
    ],
)
def test_the_tables_own_styles_do_not_count_as_styling(draw, kwargs):
    t, _, _ = draw(**kwargs)
    title = t.rows["c"].insert_title_row("G")
    assert title.rows == [3]
    empty = t.rows["a"].insert_empty_row()
    assert empty.rows == [1]


def test_insert_after_an_alignment_raises(draw):
    t, fig, _ = draw(bbox=None)
    chart = fig.add_axes((0.2, 0.6, 0.6, 0.3))
    t.align_below(chart)
    with pytest.raises(RuntimeError, match="before you align the table"):
        t.rows["c"].insert_title_row("G")


def test_a_selection_taken_before_an_insert_raises_on_use(draw):
    t, _, _ = draw()
    before = t.rows["a"]
    t.rows["c"].insert_title_row("G")
    msg = "selection taken before insert_title_row; select again"
    with pytest.raises(ValueError, match=msg):
        before.set(color="C3")
    with pytest.raises(ValueError, match=msg):
        before.bold()
    with pytest.raises(ValueError, match=msg):
        before.shade()
    with pytest.raises(ValueError, match=msg):
        mtl.Layer(before, [])
    with pytest.raises(ValueError, match=msg):
        _ = before.transform
    with pytest.raises(ValueError, match=msg):
        before.indent()
    with pytest.raises(ValueError, match=msg):
        before.insert_empty_row()
    t.rows["a"].insert_empty_row()
    with pytest.raises(ValueError, match="before insert_empty_row; select again"):
        _ = before.values
    # a new selection works
    t.rows["a"].bold()


def test_the_new_grid_takes_the_formats_and_the_styler_of_the_table(draw):
    data = pd.DataFrame({"v": [1.0, None, 3.0, 4.0]}, index=list("abcd"))
    t, _, _ = draw(data, formats={"v": "{:.2f}"}, na_rep="n/a")
    t.rows["c"].insert_title_row("G")
    assert t.loc[:, "v"].texts == ["1.00", "n/a", "3.00", "4.00"]


def test_report_theme_follows_the_new_rows(draw):
    t, fig, ax = draw(theme="report")
    t.iloc[-1].insert_empty_row("below")
    # drawn: header, a, b, c, d, empty: six rows of 50 px
    assert _regions(t)[-1] == "empty"
    fig.canvas.draw()
    rules = [a for a in ax.get_children() if a.get_gid() == "mtl-bottom-rule"]
    assert len(rules) == 1
    (_, y0), (_, y1) = rules[0].get_transform().transform(rules[0].get_xydata())
    assert y0 == pytest.approx(0.0, abs=0.01)
    assert y1 == pytest.approx(0.0, abs=0.01)
    assert t.rows["d"].get_window_extent().y0 == pytest.approx(50.0, abs=0.01)
    # the theme aligned the numbers of the new grid right, the labels left
    assert t.backend.cell(1, 1).get_text().get_horizontalalignment() == "right"
    assert t.backend.cell(1, 0).get_text().get_horizontalalignment() == "left"
    # one table, one top rule: the old grid is gone
    assert (
        len(ax.tables) + sum(type(a).__name__ == "_BlumeTable" for a in ax.artists) == 1
    )
    assert len([a for a in ax.get_children() if a.get_gid() == "mtl-top-rule"]) == 1


def test_frame_texts_survive_an_insert(draw):
    t, fig, _ = draw(bbox=(0.1, 0.1, 0.8, 0.6))
    t.frame.set_title("Sales")
    t.frame.set_source("Source: made up.")
    title = t.frame.title
    t.rows["c"].insert_title_row("G")
    assert t.frame.title is title
    assert title.artist.get_text() == "Sales"
    assert title.selection.spec is t.spec
    fig.canvas.draw()
    # the title stands 4 pt above the table: its top edge is at 0.7 * 300 px
    box = title.artist.get_window_extent()
    assert box.y0 == pytest.approx(210 + 4 / 72 * 100, abs=1.0)
    assert box.x0 == pytest.approx(40, abs=1.0)
    source = t.frame.source.artist.get_window_extent()
    assert source.y1 == pytest.approx(30 - 4 / 72 * 100, abs=1.0)


def test_label_columns_refuses_the_row_verbs(draw):
    t, _, _ = draw(rows=mtl.label_columns)
    for call in (
        lambda: t.rows["a"].indent(),
        lambda: t.rows["a"].insert_title_row("G"),
        lambda: t.rows["a"].insert_empty_row(),
    ):
        with pytest.raises(ValueError, match="label_columns"):
            call()


def test_function_and_method_are_the_same(draw):
    t, _, _ = draw()
    title = mtl.insert_title_row(t.rows["c"], "G")
    assert title.rows == [3]
    empty = mtl.insert_empty_row(t.rows["a"], where="below", height=1.5)
    assert empty.rows == [2]
    mtl.indent(t.rows["d"], 2)
    assert t.spec.rows.levels == [0, 0, 0, 2]


def test_multiindex_titles_stay_and_take_inserted_ones(draw):
    index = pd.MultiIndex.from_tuples([("Q", "b"), ("R", "c"), ("R", "d")])
    data = pd.DataFrame({"v": [1.0, 2.0, 3.0]}, index=index)
    t, _, ax = draw(data, rows=mtl.title_rows)
    # drawn: header, Q, b, R, c, d
    new = t.rows[[("R", "d")]].insert_title_row("Late")
    assert new.rows == [5]
    assert t.spec.title_labels == ("Q", "R", "Late")
    assert sorted(a.get_text() for a in _title_texts(ax)) == ["Late", "Q", "R"]
