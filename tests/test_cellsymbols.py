"""Tests for ratings and status: cell texts and colours against hand-made values."""

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.colors import to_rgba

import mpltablelayers as mtl

matplotlib.use("Agg")


@pytest.fixture
def frame():
    data = pd.DataFrame(
        {
            "score": [0, 1.2, 2.5, 3.75, 5, 7, None, -1],
            "state": ["Done", "Late", "Other", "Done", "Late", "Other", None, "Done"],
        },
        index=list("abcdefgh"),
    )
    return data


def _table(data):
    fig, ax = plt.subplots()
    ax.axis("off")
    t = mtl.table(data, ax=ax)
    return t


def test_ratings_whole_steps_round_half_up(frame):
    t = _table(frame)
    sel = t.loc[:, ["score"]]
    out = sel.ratings()
    assert out is sel
    # 1.2 -> 1, 2.5 -> 3 (half up), 3.75 -> 4, 7 clips to 5, -1 clips to 0
    expected = [
        "☆☆☆☆☆",
        "★☆☆☆☆",
        "★★★☆☆",
        "★★★★☆",
        "★★★★★",
        "★★★★★",
        "",
        "☆☆☆☆☆",
    ]
    assert sel.texts == expected


def test_ratings_half_steps(frame):
    t = _table(frame)
    sel = t.loc[:, ["score"]]
    sel.ratings(scale=3, symbols="○◐●", vmax=5, sep=" ")
    # value v shows 3 * v / 5 symbols, rounded to halves: 1.2 -> 0.72 -> 0.5,
    # 2.5 -> 1.5, 3.75 -> 2.25 -> 2.5
    assert sel.texts[:5] == ["○ ○ ○", "◐ ○ ○", "● ◐ ○", "● ● ◐", "● ● ●"]


def test_ratings_one_symbol_per_level():
    data = pd.DataFrame({"level": [1, 2, 3]}, index=list("abc"))
    t = _table(data)
    sel = t.loc[:, ["level"]].ratings(scale=1, symbols="○◐●", vmin=1, vmax=3)
    assert sel.texts == ["○", "◐", "●"]


def test_ratings_skips_header_labels_and_text(frame):
    t = _table(frame)
    t.cells[:, :].ratings(color="C3")
    assert t.header[0, ["score", "state"]].texts == ["score", "state"]
    assert t.labels[["a"]].texts == ["a"]
    assert t.loc[["a"], ["state"]].texts == ["Done"]
    cell = t.loc[["b"], ["score"]]
    assert cell.text == "★☆☆☆☆"
    assert to_rgba(t.artist[cell.positions[0]].get_text().get_color()) == to_rgba("C3")


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"scale": 0}, "scale"),
        ({"symbols": "★"}, "two symbols"),
        ({"vmin": 5, "vmax": 5}, "greater"),
    ],
)
def test_ratings_refuses_bad_arguments(frame, kwargs, match):
    t = _table(frame)
    with pytest.raises(ValueError, match=match):
        t.loc[:, ["score"]].ratings(**kwargs)


def test_status_symbol_word_and_colour(frame):
    t = _table(frame)
    sel = t.loc[:, ["state"]]
    out = mtl.status(sel, {"Done": "✓", "Late": ("■", "#c0504d")})
    assert out is sel
    assert sel.texts == [
        "✓  Done",
        "■  Late",
        "Other",
        "✓  Done",
        "■  Late",
        "Other",
        "",
        "✓  Done",
    ]
    late = t.loc[["b"], ["state"]].positions[0]
    done = t.loc[["a"], ["state"]].positions[0]
    other = t.loc[["c"], ["state"]].positions[0]
    color = {
        p: to_rgba(t.artist[p].get_text().get_color()) for p in (late, done, other)
    }
    assert color[late] == to_rgba("#c0504d")
    # no colour given: the text colour stays as for an unmapped cell
    assert color[done] == color[other]


def test_status_replaces_word_and_uses_shown_text(frame):
    t = mtl.table(frame, formats={"state": str.upper})
    sel = t.loc[["a", "b"], ["state"]]
    sel.status({"Done": "✓", "Late": "■"}, sep=" ", fontweight="bold")
    assert sel.texts == ["✓ DONE", "■ LATE"]
    assert t.artist[sel.positions[0]].get_text().get_fontweight() == "bold"
    t.loc[["d"], ["state"]].status({"Done": ("✓", None)}, word=False)
    assert t.loc[["d"], ["state"]].text == "✓"


def test_status_skips_header_and_labels(frame):
    t = _table(frame)
    t.cells[:, :].status({"state": "!", "a": "!", 0: "!"})
    assert t.header[0, ["state"]].text == "state"
    assert t.labels[["a"]].text == "a"
    # the body value 0 is a category too
    assert t.loc[["a"], ["score"]].text == "!  0.0"


@pytest.mark.filterwarnings("error::UserWarning")
@pytest.mark.parametrize(
    "symbols", ["☆★", "○◐●", "○◔◑◕●", pytest.param("☆⯪★", marks=pytest.mark.xfail)]
)
def test_ratings_symbols_render_in_default_font(symbols):
    # A glyph missing from DejaVu Sans only warns at draw time ("Glyph ...
    # missing from font"); the documented symbol sets must draw cleanly.
    with matplotlib.rc_context({"font.family": "DejaVu Sans"}):
        data = pd.DataFrame({"score": [0.0, 0.5, 1.0]}, index=list("abc"))
        t = _table(data)
        t.loc[:, ["score"]].ratings(scale=1, symbols=symbols, vmax=1)
        t.artist.figure.canvas.draw()
    plt.close("all")


@pytest.mark.filterwarnings("error::UserWarning")
def test_status_example_symbols_render_in_default_font():
    with matplotlib.rc_context({"font.family": "DejaVu Sans"}):
        data = pd.DataFrame({"s": ["Done", "On", "Risk", "Late"]}, index=list("abcd"))
        t = _table(data)
        marks = {"Done": "✓", "On": "●", "Risk": "▲", "Late": "■"}
        t.loc[:, ["s"]].status(marks)
        t.artist.figure.canvas.draw()
    plt.close("all")
