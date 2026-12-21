"""Tests for `fmt_number`, `fmt_percent` and `table(na_rep=)`.

Expected texts are written by hand.
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablelayers as mtl

matplotlib.use("Agg")

MINUS = "\N{MINUS SIGN}"


@pytest.fixture(autouse=True)
def _unicode_minus():
    with matplotlib.rc_context({"axes.unicode_minus": True}):
        yield


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (1234.567, {}, "1,234.57"),
        (1234.567, {"decimals": 0}, "1,235"),
        (-1234.567, {"decimals": 1}, MINUS + "1,234.6"),
        (1234567.891, {"thousands": None}, "1234567.89"),
        (1234567.891, {"thousands": ".", "decimal": ","}, "1.234.567,89"),
        (1234.5, {"decimals": 1, "thousands": "\u2009"}, "1\u2009234.5"),
        (2.5, {"decimals": 1, "sign": True}, "+2.5"),
        (-2.5, {"decimals": 1, "sign": True}, MINUS + "2.5"),
        (1310, {"decimals": 0}, "1,310"),
        (np.int64(1310), {"decimals": 1}, "1,310.0"),
        (np.float32(0.25), {}, "0.25"),
    ],
)
def test_fmt_number(value, kwargs, expected):
    assert mtl.fmt_number(**kwargs)(value) == expected


@pytest.mark.parametrize("value", [0, 0.0, 0.04, -0.04, -0.0])
def test_a_value_that_rounds_to_zero_has_no_sign(value):
    assert mtl.fmt_number(1, sign=True)(value) == "0.0"


def test_the_minus_follows_rcparams_at_call_time():
    write = mtl.fmt_number(1)
    with matplotlib.rc_context({"axes.unicode_minus": False}):
        assert write(-3) == "-3.0"
    assert write(-3) == MINUS + "3.0"


@pytest.mark.parametrize("value", [np.nan, None, pd.NA, pd.NaT])
def test_missing_values(value):
    assert mtl.fmt_number(1)(value) == ""
    assert mtl.fmt_number(1, na_rep="[x]")(value) == "[x]"
    assert mtl.fmt_percent(na_rep="n/a")(value) == "n/a"


def test_a_string_passes_through():
    assert mtl.fmt_number(1)("Total") == "Total"


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (0.125, {"decimals": 1}, "12.5%"),
        (0.125, {}, "12%"),
        (-0.0304, {"decimals": 1, "sign": True}, MINUS + "3.0%"),
        (0.0304, {"decimals": 1, "sign": True}, "+3.0%"),
        (12.5, {"decimals": 1, "scale": 1}, "12.5%"),
        (12.345, {"decimals": 1, "decimal": ","}, "1,234,5%"),
        (12.345, {"decimals": 1, "decimal": ",", "thousands": "."}, "1.234,5%"),
        (-0.00004, {"decimals": 2}, "0.00%"),
    ],
)
def test_fmt_percent(value, kwargs, expected):
    assert mtl.fmt_percent(**kwargs)(value) == expected


def test_negative_decimals_raise():
    with pytest.raises(ValueError, match="decimals"):
        mtl.fmt_number(-1)


# In a table


@pytest.fixture
def ax():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    yield ax
    plt.close(fig)


def _body_texts(t, col):
    return [t.backend.cell(*p).get_text().get_text() for p in t.loc[:, col].positions]


def test_formats_take_a_formatter(ax):
    data = pd.DataFrame({"a": [-1234.5, 2.0], "b": [0.5, 0.125]})
    t = mtl.table(
        data, ax=ax, formats={"a": mtl.fmt_number(1), "b": mtl.fmt_percent(1)}
    )
    assert _body_texts(t, "a") == [MINUS + "1,234.5", "2.0"]
    assert _body_texts(t, "b") == ["50.0%", "12.5%"]


def test_table_na_rep_fills_every_missing_body_value(ax):
    data = pd.DataFrame({"a": [1.0, np.nan], "b": [None, "x"], "c": [np.nan, 2.0]})
    t = mtl.table(data, ax=ax, na_rep="–", formats={"c": "{:.1f}"})
    assert _body_texts(t, "a") == ["1.0", "–"]
    assert _body_texts(t, "b") == ["–", "x"]
    # a format string is not called on a missing value; the table's symbol shows
    assert _body_texts(t, "c") == ["–", "2.0"]


def test_without_na_rep_missing_values_stay_empty(ax):
    t = mtl.table(pd.DataFrame({"a": [1.0, np.nan]}), ax=ax)
    assert _body_texts(t, "a") == ["1.0", ""]


def test_formatter_na_rep_wins_over_the_table_na_rep(ax):
    data = pd.DataFrame({"a": [1.0, np.nan], "b": [np.nan, 2.0]})
    t = mtl.table(
        data,
        ax=ax,
        na_rep="–",
        formats={"a": mtl.fmt_number(1, na_rep="[x]"), "b": mtl.fmt_number(2)},
    )
    assert _body_texts(t, "a") == ["1.0", "[x]"]
    # without its own symbol, a formatter takes the table's
    assert _body_texts(t, "b") == ["–", "2.00"]


def test_set_text_formats_per_row(ax):
    data = pd.DataFrame(
        {"Actual": [48.6, 1310.0], "Target": [50.0, np.nan]},
        index=["Revenue", "Customers"],
    )
    t = mtl.table(data, ax=ax)
    t.loc[["Revenue"], :].set(text=mtl.fmt_number(1))
    # set skips missing values unless na_action=None
    t.loc[["Customers"], :].set(text=mtl.fmt_number(0, na_rep="[x]"), na_action=None)
    assert _body_texts(t, "Actual") == ["48.6", "1,310"]
    assert _body_texts(t, "Target") == ["50.0", "[x]"]


def test_set_keeps_the_text_of_missing_values_without_na_rep(ax):
    t = mtl.table(pd.DataFrame({"a": [np.nan, 2.0]}), ax=ax, na_rep="–")
    t.loc[:, :].set(text=mtl.fmt_number(0))
    assert _body_texts(t, "a") == ["–", "2"]


def test_set_writes_the_na_rep_of_the_formatter(ax):
    t = mtl.table(pd.DataFrame({"a": [np.nan]}), ax=ax, na_rep="–")
    t.loc[:, :].set(text=mtl.fmt_number(0, na_rep="[x]"), na_action="ignore")
    assert _body_texts(t, "a") == ["–"]
    t.loc[:, :].set(text=mtl.fmt_number(0, na_rep="[x]"))
    assert _body_texts(t, "a") == ["[x]"]
