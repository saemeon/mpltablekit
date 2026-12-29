"""Tests for `table(theme=)`.

Expected texts, decimals and alignments are written by hand.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk
from mpltablekit import _themes

matplotlib.use("Agg")

MINUS = "\N{MINUS SIGN}"
DASH = "\N{EN DASH}"


@pytest.fixture(autouse=True)
def _unicode_minus():
    with matplotlib.rc_context({"axes.unicode_minus": True}):
        yield
    plt.close("all")


def frame() -> pd.DataFrame:
    data = pd.DataFrame(
        {
            "City": ["Bern", "Basel", "Zug"],
            "Pop": [134000, -173000, 31000],
            "Rain": [1.25, np.nan, -0.5],
            "Temp": [8.1, 9.3, 7.7],
            "Open": [True, False, True],
        },
        index=pd.Index(["a", "b", "c"], name="Code"),
    )
    return data


def draw(data: pd.DataFrame, **kwargs) -> mtk.Table:
    _, ax = plt.subplots()
    t = mtk.table(data, ax=ax, **kwargs)
    return t


def texts(t: mtk.Table) -> list[list[str]]:
    rows, cols = t.spec.shape
    return [
        [t.backend.cell(r, c).get_text().get_text() for c in range(cols)]
        for r in range(rows)
    ]


def has(t: mtk.Table) -> list[list[str]]:
    rows, cols = t.spec.shape
    return [
        [t.backend.cell(r, c).get_text().get_ha() for c in range(cols)]
        for r in range(rows)
    ]


# --------------------------------------------------------------------------------------
# decimals by column


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([1412.3, 5.2, 688.0], 1),
        ([5.25, 1.0], 2),
        ([3.0, 4.0, -2.0], 0),
        ([np.nan, 2.5], 1),
        ([np.nan, np.nan], 0),
        # not exact at 2 decimals: 3 significant digits of the median |value|
        ([230.123, 229.555, 231.777], 0),  # median 230.1 -> 3 - 1 - 2 = 0
        ([12.3456, 11.1111, 11.7333], 1),  # median 11.73 -> 3 - 1 - 1 = 1
        ([3.0714, 2.9999, 3.1234], 2),  # median 3.07 -> 3 - 1 - 0 = 2
        ([0.31234, 0.30001, 0.29999], 2),  # median 0.30 -> 3, clamped to 2
        ([-1500.123, 2000.456], 0),
    ],
)
def test_decimals(values, expected):
    assert _themes.decimals(pd.Series(values, dtype=float)) == expected


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        # integer-valued floats: no decimals
        ([12.0, 7.0, 140.0], ["12", "7", "140"]),
        # a mix of 1 and 2 decimals: 2 for every value (G3)
        ([1.5, 2.25, 3.1], ["1.50", "2.25", "3.10"]),
        # large values, exact at 0 decimals: thousand separators
        ([1234567.0, 2345678.0, 98765.0], ["1,234,567", "2,345,678", "98,765"]),
        # large computed values: median 234,567.9 -> 3 - 1 - 5 < 0 -> 0
        ([123456.789, 234567.891, 345678.912], ["123,457", "234,568", "345,679"]),
    ],
)
def test_drawn_decimals_of_hand_made_columns(values, expected):
    t = draw(pd.DataFrame({"v": values}), theme="report")
    assert [row[1] for row in texts(t)[1:]] == expected


# --------------------------------------------------------------------------------------
# texts


def test_report_texts():
    t = draw(frame(), theme="report")
    assert texts(t) == [
        ["Code", "City", "Pop", "Rain", "Temp", "Open"],
        ["a", "Bern", "134,000", "1.25", "8.1", "True"],
        ["b", "Basel", MINUS + "173,000", DASH, "9.3", "False"],
        ["c", "Zug", "31,000", MINUS + "0.50", "7.7", "True"],
    ]


def test_report_alignment_by_dtype():
    t = draw(frame(), theme="report")
    # label, text, int, float, float, bool
    line = ["left", "left", "right", "right", "right", "left"]
    assert has(t) == [line] * 4


def test_numeric_index_is_right_aligned_with_its_name():
    data = pd.DataFrame(
        {"Store": ["Mill", "Oak"], "Score": [91.4, 89.8]},
        index=pd.Index([1, 2], name="Rank"),
    )
    t = draw(data, theme="report")
    assert texts(t) == [["Rank", "Store", "Score"], ["1", "Mill", "91.4"],
                        ["2", "Oak", "89.8"]]  # fmt: skip
    assert [row[0] for row in has(t)] == ["right"] * 3


def test_no_index_name_leaves_the_corner_empty():
    t = draw(frame().rename_axis(None), theme="report")
    assert texts(t)[0][0] == ""


def test_corner_names_per_label_column():
    index = pd.MultiIndex.from_tuples(
        [("N", "x"), ("N", "y"), ("S", "z")], names=["region", "town"]
    )
    data = pd.DataFrame({"v": [1, 2, 3]}, index=index)
    t = draw(data, theme="report", rows=mtk.RowStyle(mode="columns"))
    assert texts(t)[0][:2] == ["region", "town"]


def test_corner_name_of_innermost_level_in_one_label_column():
    index = pd.MultiIndex.from_tuples(
        [("N", "x"), ("N", "y"), ("S", "z")], names=["region", "town"]
    )
    data = pd.DataFrame({"v": [1, 2, 3]}, index=index)
    t = draw(data, theme="report", rows=mtk.title_rows)
    assert texts(t)[0][0] == "town"


def test_spans_stay_centred_and_single_columns_align():
    columns = pd.MultiIndex.from_tuples([("2025", "Q1"), ("2025", "Q2"), ("Note", "")])
    data = pd.DataFrame([[1.5, 2.5, "ok"], [3.5, 4.5, "late"]], columns=columns)
    t = draw(data, theme="report")
    spans = [s for s in t._span_texts.get((0, 1), [])]
    assert spans and all(s.text.get_ha() == "center" for s in spans)
    # bottom header level: Q1, Q2 right (numbers); the text column left
    assert has(t)[1][1:] == ["right", "right", "left"]


# --------------------------------------------------------------------------------------
# precedence


def test_formats_win_per_column():
    t = draw(frame(), theme="report", formats={"Temp": "{:.3f}"})
    assert [row[4] for row in texts(t)[1:]] == ["8.100", "9.300", "7.700"]
    # other columns keep the theme's formats
    assert texts(t)[1][2] == "134,000"


def test_na_rep_wins():
    t = draw(frame(), theme="report", na_rep="[x]")
    assert texts(t)[2][3] == "[x]"


def test_header_style_keeps_its_alignment():
    t = draw(frame(), theme="report", header=mtk.HeaderStyle(align="center"))
    assert has(t)[0][1:] == ["center"] * 5
    # the body still follows the theme
    assert has(t)[1][2] == "right"


def test_cellloc_keeps_the_body_alignment():
    t = draw(frame(), theme="report", cellLoc="center")
    assert [h for h in has(t)[1][1:]] == ["center"] * 5


def test_rows_style_keeps_its_label_alignment():
    data = pd.DataFrame({"v": [1, 2]}, index=pd.Index([10, 20], name="n"))
    t = draw(data, theme="report", rows=mtk.RowStyle())
    assert [row[0] for row in has(t)[1:]] == ["left", "left"]


def test_set_after_table_wins():
    t = draw(frame(), theme="report")
    t.loc[:, ["Pop"]].set(ha="center")
    assert [row[2] for row in has(t)[1:]] == ["center"] * 3


# --------------------------------------------------------------------------------------
# no theme


def test_default_output_unchanged():
    t = draw(frame())
    assert texts(t) == [
        ["", "City", "Pop", "Rain", "Temp", "Open"],
        ["a", "Bern", "134000", "1.25", "8.1", "True"],
        ["b", "Basel", "-173000", "", "9.3", "False"],
        ["c", "Zug", "31000", "-0.5", "7.7", "True"],
    ]
    assert has(t) == [["right"] * 6] * 4


def test_unknown_theme():
    with pytest.raises(ValueError, match="'paper': use a Theme or one of 'report'"):
        draw(frame(), theme="paper")


# ----------------------------------------------------------------------------
# public themes


def test_a_theme_object_draws_as_its_registered_name():
    assert texts(draw(frame(), theme=mtk.report_theme)) == texts(
        draw(frame(), theme="report")
    )


def test_theme_fields_apply_and_arguments_win():
    theme = mtk.Theme(rows=mtk.indented_rows, na_rep="none", fontsize=7)
    t = draw(frame(), theme=theme)
    assert t.loc["b", "Rain"].text == "none"
    assert t._sizes.fontsize == 7
    assert t._sizes.indent == 1.0
    t = draw(frame(), theme=theme, na_rep="x", fontsize=9)
    assert t.loc["b", "Rain"].text == "x"
    assert t._sizes.fontsize == 9


def _styled_theme(calls):
    def style(t):
        calls.append(t)
        t.header[:].set(facecolor="navy")
        t.rows["b"].shade("gold")

    return mtk.Theme(style=style)


def _shaded_rows(t):
    t.artist.get_figure().canvas.draw()
    (layer,) = t.layers["shade"]
    return layer.selection.rows


def test_style_runs_again_after_an_insert_and_leaves_one_layer():
    calls = []
    t = draw(frame(), theme=_styled_theme(calls))
    assert _shaded_rows(t) == [2]
    t.rows["a"].insert_title_row("Towns")
    assert calls == [t, t]
    # header 0, title 1, a 2, b 3
    assert _shaded_rows(t) == [3]
    assert t.header[:, "Pop"].get_table().backend.cell(0, 2).get_facecolor()[:3] == (
        matplotlib.colors.to_rgb("navy")
    )
    # a second insert still works: the style does not count as styling
    t.rows["c"].insert_empty_row()
    assert len(t.layers) == 1


def test_styling_after_the_theme_still_stops_an_insert():
    t = draw(frame(), theme=_styled_theme([]))
    t.body.bold()
    with pytest.raises(RuntimeError, match="insert rows before"):
        t.rows["a"].insert_title_row("Towns")


def test_a_layer_of_the_style_removed_by_the_caller_does_not_stop_an_insert():
    t = draw(frame(), theme=_styled_theme([]))
    t.layers["shade"][0].remove()
    t.rows["a"].insert_title_row("Towns")
    assert len(t.layers) == 1


def test_style_cannot_insert_rows():
    theme = mtk.Theme(style=lambda t: t.rows["a"].insert_title_row("x"))
    with pytest.raises(RuntimeError, match="style function of a theme"):
        draw(frame(), theme=theme)


def test_register_theme(monkeypatch):
    monkeypatch.setattr(_themes, "_THEMES", dict(_themes._THEMES))
    theme = mtk.Theme(na_rep="n/a")
    mtk.register_theme("house", theme)
    assert draw(frame(), theme="house").loc["b", "Rain"].text == "n/a"
    with pytest.raises(ValueError, match="already registered"):
        mtk.register_theme("house", theme)
    mtk.register_theme("house", mtk.Theme(na_rep="-"), force=True)
    assert draw(frame(), theme="house").loc["b", "Rain"].text == "-"
    with pytest.raises(TypeError, match="must be a Theme"):
        mtk.register_theme("other", "report")  # ty: ignore[invalid-argument-type]


# ---- minimal and striped

GROUPED = pd.DataFrame(
    {"v": [1.0, 2.0, 3.0, 4.0, 5.0]},
    index=pd.MultiIndex.from_tuples(
        [("A", "a"), ("A", "b"), ("A", "c"), ("B", "d"), ("B", "e")]
    ),
)


def fills(t: mtk.Table) -> list[bool]:
    """Return whether each drawn row is shaded with the grey of the stripes."""
    grey = (0.95, 0.95, 0.95, 1.0)
    rows, _ = t.spec.shape
    return [t.backend.cell(r, 1).get_facecolor() == grey for r in range(rows)]


@pytest.mark.parametrize("name", ["minimal", "striped"])
def test_the_other_themes_write_the_values_as_report_does(name):
    report, other = draw(frame(), theme="report"), draw(frame(), theme=name)
    assert texts(other) == texts(report)
    assert has(other) == has(report)


def test_striped_shades_every_other_row_and_starts_again_below_a_title():
    t = draw(GROUPED, theme="striped", rows=mtk.title_rows)
    # header, A, a, b, c, B, d, e
    assert fills(t) == [False, False, True, False, True, False, True, False]
    assert t.backend.cell(0, 1).get_text().get_fontweight() == "bold"


def test_stripes_follow_an_inserted_row():
    t = draw(frame(), theme="striped")
    assert fills(t) == [False, True, False, True]
    t.rows["c"].insert_title_row("Last")
    assert fills(t) == [False, True, False, False, True]


def test_minimal_draws_a_line_below_each_row_but_the_last():
    t = draw(GROUPED, theme="minimal", header=mtk.plain_header)
    edges = [t.backend.cell(r, 1).visible_edges for r in range(t.spec.shape[0])]
    # header, title A, a, b, c, title B, d, e
    assert edges[:-1] == ["B"] * (len(edges) - 1)
    assert edges[-1] == ""
    assert t.backend.cell(0, 1).get_text().get_color() == "0.4"


@pytest.mark.parametrize("name", ["minimal", "striped"])
def test_the_height_of_a_row_style_wins(name):
    style = mtk.RowStyle(mode="titles", title_props={"height": 2.0})
    t = draw(GROUPED, theme=name, rows=style)
    t.artist.figure.canvas.draw()
    title, body = (t.cells[r, 0].get_window_extent().height for r in (1, 2))
    assert title / body == pytest.approx(2.0 / 1.3)


@pytest.mark.parametrize("name", ["minimal", "striped"])
def test_the_themes_draw_a_table_without_rows_or_with_header_levels(name):
    data = pd.DataFrame(
        [[1, 2]], columns=pd.MultiIndex.from_tuples([("x", "a"), ("x", "b")])
    )
    draw(data, theme=name).artist.figure.canvas.draw()
    draw(frame().iloc[:0], theme=name).artist.figure.canvas.draw()
