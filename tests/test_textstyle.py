"""Short text verbs `bold`, `italic` and `color`: shortcuts for one `set` property.

The table of `_make` has columns Status (text) and Change (numbers), rows p to s,
with no row style, so body row i is drawn row i + 1 and column j drawn column
j + 1:

    row 0 (header):  ""  Status  Change
    row 1 (body):    p   Late    -2
    row 2 (body):    q   Done    3
    row 3 (body):    r   Open    NaN
    row 4 (body):    s   None    0
"""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl

matplotlib.use("Agg")

DATA = pd.DataFrame(
    {"Status": ["Late", "Done", "Open", None], "Change": [-2, 3, np.nan, 0]},
    index=["p", "q", "r", "s"],
)
BLACK = to_rgba("black")
RED = to_rgba("red")
GREY = to_rgba("grey")


@pytest.fixture
def t():
    fig, ax = plt.subplots()
    table = mtl.table(DATA, ax=ax)
    yield table
    plt.close(fig)


def _text(t, row, col):
    return t.backend.cell(row, col).get_text()


def _weights(t, col):
    return [_text(t, row, col).get_fontweight() for row in range(1, 5)]


def _styles(t, col):
    return [_text(t, row, col).get_fontstyle() for row in range(1, 5)]


def _colors(t, col):
    return [to_rgba(_text(t, row, col).get_color()) for row in range(1, 5)]


def test_bold_sets_fontweight_and_returns_the_selection(t):
    sel = t.loc[["p", "q"], :]
    assert sel.bold() is sel
    assert _weights(t, 1) == ["bold", "bold", "normal", "normal"]
    assert _weights(t, 2) == ["bold", "bold", "normal", "normal"]


def test_bold_false_undoes(t):
    t.loc[:, :].bold()
    t.loc[["q"], :].bold(False)
    assert _weights(t, 1) == ["bold", "normal", "bold", "bold"]


def test_bold_none_leaves_cells_unchanged(t):
    t.loc[["p"], :].bold()
    t.loc[:, :].bold(None)
    assert _weights(t, 1) == ["bold", "normal", "normal", "normal"]


def test_bold_function_of_the_value(t):
    # Change: -2 < 0 bold, 3 not bold (normal), NaN skipped, 0 not bold
    t.loc[:, "Change"].bold(lambda v: v < 0)
    assert _weights(t, 2) == ["bold", "normal", "normal", "normal"]


def test_bold_function_false_undoes_a_bold_cell(t):
    t.loc[:, "Change"].bold()
    t.loc[:, "Change"].bold(lambda v: v < 0)
    # NaN < 0 is False, as in pandas, so the NaN cell goes back to normal too
    assert _weights(t, 2) == ["bold", "normal", "normal", "normal"]


def test_bold_accepts_numpy_bool(t):
    t.loc[:, "Change"].bold(lambda v: np.bool_(v > 0))
    assert _weights(t, 2) == ["normal", "bold", "normal", "normal"]


def test_bold_mapping_leaves_missing_keys_unchanged(t):
    t.loc[:, :].bold()
    t.loc[:, "Status"].bold({"Late": True, "Done": False})
    # Late bold, Done normal, Open no key (stays bold), None skipped (stays bold)
    assert _weights(t, 1) == ["bold", "normal", "bold", "bold"]


def test_bold_refuses_a_non_bool(t):
    with pytest.raises(TypeError, match="True, False or None"):
        t.loc[:, :].bold("heavy")
    with pytest.raises(TypeError, match="True, False or None"):
        t.loc[:, "Change"].bold(lambda v: 1)


def test_italic_sets_fontstyle(t):
    sel = t.loc[:, "Status"]
    assert sel.italic() is sel
    assert _styles(t, 1) == ["italic"] * 4
    assert _styles(t, 2) == ["normal"] * 4
    t.loc[["p"], "Status"].italic(False)
    assert _styles(t, 1) == ["normal", "italic", "italic", "italic"]


def test_italic_mapping(t):
    t.loc[:, "Status"].italic({"Open": True})
    assert _styles(t, 1) == ["normal", "normal", "italic", "normal"]


def test_color_value(t):
    sel = t.loc[["q"], :]
    assert sel.color("red") is sel
    assert _colors(t, 1) == [BLACK, RED, BLACK, BLACK]
    assert _colors(t, 2) == [BLACK, RED, BLACK, BLACK]


def test_color_mapping_leaves_missing_keys_unchanged(t):
    t.loc[:, "Status"].color({"Late": "red", "Done": "grey"})
    # Open is no key, None has no value: both stay black
    assert _colors(t, 1) == [RED, GREY, BLACK, BLACK]


def test_color_function(t):
    t.loc[:, "Change"].color(lambda v: "red" if v < 0 else None)
    assert _colors(t, 2) == [RED, BLACK, BLACK, BLACK]


def test_color_mapping_on_header_labels(t):
    # a selection without body cells maps its labels, as `set` does
    t.header[0, :].color({"Change": "red"})
    assert to_rgba(_text(t, 0, 2).get_color()) == RED
    assert to_rgba(_text(t, 0, 1).get_color()) == BLACK


def test_verbs_chain(t):
    t.loc[["p"], :].bold().italic().color("red")
    text = _text(t, 1, 1)
    assert (text.get_fontweight(), text.get_fontstyle()) == ("bold", "italic")
    assert to_rgba(text.get_color()) == RED


def test_function_and_method_are_the_same(t):
    mtl.bold(t.loc[["p"], :])
    mtl.italic(t.loc[["p"], :])
    mtl.color(t.loc[["p"], :], "red")
    text = _text(t, 1, 2)
    assert (text.get_fontweight(), text.get_fontstyle()) == ("bold", "italic")
    assert to_rgba(text.get_color()) == RED
