"""Selection.values of every cell, and Selection.set with callables.

The table of `_table` has a MultiIndex header (A over x and y, B over z) and a
MultiIndex row index (P over a and b, Q over c). Drawn with the default row
style, it is:

    row 0 (header 0):  ""  A    A     B
    row 1 (header 1):  ""  x    y     z
    row 2 (title P):   P   ""   ""    ""
    row 3 (body):      a   1    -2.0  3
    row 4 (body):      b   4    NaN   -6
    row 5 (title Q):   Q   ""   ""    ""
    row 6 (body):      c   7    8.0   9
"""

import math

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl

matplotlib.use("Agg")

COLUMNS = pd.MultiIndex.from_tuples([("A", "x"), ("A", "y"), ("B", "z")])
INDEX = pd.MultiIndex.from_tuples([("P", "a"), ("P", "b"), ("Q", "c")])
DATA = pd.DataFrame(
    [[1, -2.0, 3], [4, np.nan, -6], [7, 8.0, 9]], index=INDEX, columns=COLUMNS
)
BLACK = to_rgba("black")
RED = to_rgba("red")


@pytest.fixture
def make():
    figures = []

    def _make(data=DATA, **kwargs):
        fig, ax = plt.subplots()
        figures.append(fig)
        t = mtl.table(data, ax=ax, **kwargs)
        return t

    yield _make
    for fig in figures:
        plt.close(fig)


def _row(t, row):
    return t.cells[row, :].values


def _color(t, row, col):
    return to_rgba(t.backend.cell(row, col).get_text().get_color())


def _same(got, expected):
    assert len(got) == len(expected)
    for g, e in zip(got, expected, strict=True):
        if isinstance(e, float) and math.isnan(e):
            assert isinstance(g, float) and math.isnan(g)
        else:
            assert g == e


# values


def test_values_header_rows_give_the_column_label_at_their_level(make):
    t = make()
    assert _row(t, 0) == [None, "A", "A", "B"]
    assert _row(t, 1) == [None, "x", "y", "z"]


def test_values_title_rows_give_their_title(make):
    t = make()
    assert _row(t, 2) == ["P", "P", "P", "P"]
    assert _row(t, 5) == ["Q", "Q", "Q", "Q"]
    assert t.titles.values == ["P"] * 4 + ["Q"] * 4


def test_values_label_column_gives_the_row_label(make):
    t = make()
    _same(_row(t, 3), ["a", 1, -2.0, 3])
    _same(_row(t, 4), ["b", 4, np.nan, -6])
    assert t.labels[:].values == ["a", "b", "c"]


def test_values_label_columns_give_the_row_label_at_their_level(make):
    t = make(rows=mtl.RowStyle(mode="columns"))
    # rows: header 0, header 1, then the three body rows; two label columns
    _same(_row(t, 2), ["P", "a", 1, -2.0, 3])
    _same(_row(t, 3), ["P", "b", 4, np.nan, -6])
    _same(_row(t, 4), ["Q", "c", 7, 8.0, 9])
    assert _row(t, 0) == [None, None, "A", "A", "B"]


def test_values_flat_index_and_columns(make):
    data = pd.DataFrame({"u": [1, 2], "v": [3, 4]}, index=["r1", "r2"])
    t = make(data)
    assert t.cells[:, :].values == [None, "u", "v", "r1", 1, 3, "r2", 2, 4]


def test_values_empty_rows_and_columns_are_none(make):
    data = pd.DataFrame({"u": [1, None, 2], "v": [3, None, 4]}, index=["r1", "", "r2"])
    t = make(data, empty_cols=[1])
    # rows: header, r1, empty, r2; columns: label, u, empty, v
    assert [tr.region for tr in t.spec.drawn_rows] == [
        "header",
        "body",
        "empty",
        "body",
    ]
    assert [tr.region for tr in t.spec.drawn_cols] == ["label", "body", "empty", "body"]
    assert _row(t, 0) == [None, "u", None, "v"]
    assert _row(t, 2) == [None, None, None, None]
    assert t.cells[1, 2].values == [None]


# set with callables


def test_set_callable_gets_the_value_of_each_body_cell(make):
    t = make()
    calls = []
    t.loc[:, :].set(color=lambda v: calls.append(v))
    _same(calls, [1, -2.0, 3, 4, np.nan, -6, 7, 8.0, 9])


def test_set_callable_on_a_mixed_selection_runs_on_body_cells_only(make):
    t = make()
    calls = []

    def red_if_negative(v):
        calls.append(v)
        return "red" if v < 0 else None

    t.cells[:, :].set(color=red_if_negative)
    _same(calls, [1, -2.0, 3, 4, np.nan, -6, 7, 8.0, 9])
    assert _color(t, 3, 2) == RED  # -2.0
    assert _color(t, 4, 3) == RED  # -6
    assert _color(t, 3, 1) == BLACK  # 1: None leaves it unchanged
    assert _color(t, 1, 1) == BLACK  # header x
    assert _color(t, 3, 0) == BLACK  # label a


def test_set_callable_on_header_cells_runs_on_their_labels(make):
    t = make()
    calls = []

    def red_y(v):
        calls.append(v)
        return "red" if v == "y" else None

    t.header[1, :].set(color=red_y)
    assert calls == ["x", "y", "z"]
    assert _color(t, 1, 2) == RED
    assert _color(t, 1, 1) == BLACK


def test_set_callable_on_header_and_label_cells_runs_on_all(make):
    t = make()
    calls = []
    (t.header[1, :] | t.labels[:]).set(color=lambda v: calls.append(v))
    assert sorted(calls) == ["a", "b", "c", "x", "y", "z"]


def test_set_callable_with_na_action_ignore_skips_nan(make):
    t = make()
    calls = []
    t.loc[:, ("A", "y")].set(color=lambda v: calls.append(v), na_action="ignore")
    assert calls == [-2.0, 8.0]


def test_set_callable_gets_nan_by_default(make):
    t = make()
    calls = []
    t.loc[:, ("A", "y")].set(color=lambda v: calls.append(v))
    _same(calls, [-2.0, np.nan, 8.0])


def test_set_callable_gets_none_of_a_corner_cell(make):
    t = make()
    calls = []
    t.cells[0:2, 0].set(color=lambda v: calls.append(v))
    assert calls == [None, None]


def test_set_callable_with_na_action_ignore_skips_a_corner_cell(make):
    t = make()
    calls = []
    t.cells[0:2, 0].set(color=lambda v: calls.append(v), na_action="ignore")
    assert calls == []


def test_set_callable_returning_none_leaves_the_property(make):
    t = make()
    t.loc[:, :].set(color="blue")
    t.loc[:, :].set(color=lambda v: "red" if v < 0 else None)
    assert _color(t, 3, 1) == to_rgba("blue")
    assert _color(t, 3, 2) == RED


def test_set_mixes_constants_and_callables(make):
    t = make()
    t.loc[:, :].set(fontweight="bold", facecolor=lambda v: "0.9" if v > 5 else None)
    assert t.backend.cell(3, 1).get_text().get_fontweight() == "bold"
    assert to_rgba(t.backend.cell(6, 1).get_facecolor()) == to_rgba("0.9")
    assert to_rgba(t.backend.cell(3, 1).get_facecolor()) != to_rgba("0.9")


def test_set_callable_text_gets_the_value(make):
    t = make()
    t.loc[:, ("B", "z")].set(text=lambda v: f"{v:+d}")
    assert t.backend.cell(3, 3).get_text().get_text() == "+3"
    assert t.backend.cell(4, 3).get_text().get_text() == "-6"


def test_set_callable_on_a_spanning_header_label(make):
    t = make()
    t.header[0, :].set(fontweight=lambda v: "bold" if v == "A" else None)
    spans = {id(s): s for s in t._span_texts.get((0, 1), [])}
    assert spans, "the A label spans two columns"
    for span in spans.values():
        assert span.text.get_fontweight() == "bold"


def test_set_rejects_an_unknown_na_action(make):
    t = make()
    with pytest.raises(ValueError, match="na_action"):
        t.loc[:, :].set(color=lambda v: None, na_action="skip")


def test_set_callable_returns_the_selection(make):
    t = make()
    sel = t.loc[:, :]
    assert sel.set(color=lambda v: None) is sel


# verbs that draw by the data value skip header and label cells, also numeric ones

NUMERIC = pd.DataFrame([[1.0, -2.0], [3.0, 4.0]], index=[10, 20], columns=[2024, 2025])


def test_heat_colours_body_cells_only(make):
    t = make(NUMERIC)
    group = t.cells[:, :].heat().layers["heat"][-1]
    assert sorted(layer.selection.positions[0] for layer in group) == [
        (1, 1),
        (1, 2),
        (2, 1),
        (2, 2),
    ]


def test_data_bars_draw_in_body_cells_only(make):
    t = make(NUMERIC)
    group = t.cells[:, :].data_bars().layers["data_bars"][-1]
    bars = [layer for layer in group if layer.get_label() == "bars"]
    assert sorted(layer.selection.positions[0] for layer in bars) == [
        (1, 1),
        (1, 2),
        (2, 1),
        (2, 2),
    ]


def test_icons_draw_in_body_cells_only(make):
    t = make(NUMERIC)
    group = t.cells[:, :].icons([0], ["-", "+"]).layers["icons"][-1]
    assert len(group) == 4


def test_images_draw_in_body_cells_only(make):
    t = make(NUMERIC)
    pixel = np.zeros((1, 1, 3))
    group = t.cells[:, :].images(lambda v: pixel).layers["images"][-1]
    assert len(group) == 4


def test_map_cells_skips_header_and_label_cells(make):
    t = make(NUMERIC)
    mtl.map_cells(mtl.TextLayer, t.cells[:, :], "*", (0.9, 0.5))
    group = t.layers["map_cells"][-1]
    assert len(group) == 4


# one cell: value, text, region; all cells: texts, regions


def test_texts_give_the_shown_text_after_formats(make):
    t = make(formats={("A", "y"): "{:.1f} °C"})
    assert t.loc[:, ("A", "y")].texts == ["-2.0 °C", "", "8.0 °C"]
    assert t.cells[1, :].texts == ["", "x", "y", "z"]
    assert t.labels[:].texts == ["a", "b", "c"]


def test_texts_of_a_cell_under_a_spanning_label_give_the_label(make):
    t = make()
    assert t.cells[0, 1:3].texts == ["A", "A"]


def test_regions_give_the_row_and_column_region(make):
    t = make()
    assert t.cells[0, 0:2].regions == [("header", "label"), ("header", "body")]
    assert t.cells[2:4, 0].regions == [("title", "label"), ("body", "label")]


def test_one_cell_accessors(make):
    t = make()
    cell = t.loc[("P", "a"), ("A", "y")]
    assert cell.value == -2.0
    assert cell.text == "-2.0"
    assert cell.region == ("body", "body")
    assert t.cells[0, 3].value == "B"


@pytest.mark.parametrize("name", ["value", "text", "region"])
def test_one_cell_accessors_refuse_several_cells(make, name):
    t = make()
    with pytest.raises(ValueError, match=f"{name} needs a selection of one cell"):
        getattr(t.loc[:, ("A", "y")], name)


# set(pass_cell=True)


def test_pass_cell_gives_each_callable_the_one_cell_selection(make):
    t = make(formats={("A", "y"): "{:.1f}"})
    seen = []

    def record(cell):
        seen.append((cell.value, cell.text, cell.region, cell.keys()[0]))
        return None

    t.loc[:, ("A", "y")].set(color=record, na_action="ignore", pass_cell=True)
    assert seen == [
        (-2.0, "-2.0", ("body", "body"), (("P", "a"), ("A", "y"))),
        (8.0, "8.0", ("body", "body"), (("Q", "c"), ("A", "y"))),
    ]


def test_pass_cell_follows_the_same_cells_rule(make):
    t = make()
    calls = []
    t.cells[:, :].set(color=lambda cell: calls.append(cell.region), pass_cell=True)
    assert calls == [("body", "body")] * 9
    calls.clear()
    t.cells[0:2, :].set(
        color=lambda cell: calls.append(cell.value), na_action="ignore", pass_cell=True
    )
    assert calls == ["A", "A", "B", "x", "y", "z"]


def test_pass_cell_includes_nan_by_default(make):
    t = make()
    calls = []
    t.loc[:, ("A", "y")].set(color=lambda cell: calls.append(cell.text), pass_cell=True)
    assert calls == ["-2.0", "", "8.0"]


def test_pass_cell_sets_what_the_callable_returns(make):
    t = make()
    t.loc[:, :].set(
        color=lambda cell: "red" if cell.text.startswith("-") else None,
        pass_cell=True,
    )
    assert _color(t, 3, 2) == RED
    assert _color(t, 3, 1) == BLACK


def test_values_texts_and_set_on_a_plottable_table():
    plottable = pytest.importorskip(
        "plottable", reason="plottable is not installed (uv sync --group doc)"
    )
    data = pd.DataFrame({"a": [1, -2], "b": [3, 4]}, index=pd.Index(["x", "y"]))
    fig, ax = plt.subplots()
    try:
        t = mtl.Table.wrap(plottable.Table(data, ax=ax))
        assert t.cells[:, :].values == [None, "a", "b", "x", 1, 3, "y", -2, 4]
        assert t.cells[0, :].texts[1:] == ["a", "b"]
        t.loc[:, :].set(color=lambda v: "red" if v < 0 else None)
        assert to_rgba(t.backend.cell(2, 1).text.get_color()) == RED
        assert to_rgba(t.backend.cell(1, 1).text.get_color()) != RED
    finally:
        plt.close(fig)


def test_map_cells_draws_on_missing_cells_but_not_on_headers(make):
    # nine body cells, one of them NaN; header and label cells are no data
    t = make()
    mtl.map_cells(mtl.TextLayer, t.cells[:, :], "*", (0.9, 0.5))
    assert len(t.layers["map_cells"][-1]) == 9


def test_map_cells_draws_on_a_selection_of_label_cells(make):
    t = make()
    mtl.map_cells(mtl.TextLayer, t.labels[:], "*", (0.9, 0.5))
    assert len(t.layers["map_cells"][-1]) == 3


# set(na_action="ignore") with fixed values


def test_set_fixed_value_with_na_action_ignore_skips_missing_cells(make):
    t = make()
    t.loc[:, ("A", "y")].set(color="red", na_action="ignore")
    assert [_color(t, row, 2) for row in (3, 4, 6)] == [RED, BLACK, RED]


def test_set_fixed_value_changes_missing_cells_by_default(make):
    t = make()
    t.loc[:, ("A", "y")].set(color="red")
    assert _color(t, 4, 2) == RED


def test_set_with_only_missing_cells_and_ignore_changes_nothing(make):
    t = make()
    sel = t.loc[("P", "b"), ("A", "y")]
    assert sel.set(color="red", height=3, na_action="ignore") is sel
    assert _color(t, 4, 2) == BLACK
    # the callable does not fall back to the header label beside a missing cell
    calls = []
    both = sel | t.header[1, :]
    both.set(color=lambda v: calls.append(v), na_action="ignore")
    assert calls == []
