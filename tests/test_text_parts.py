"""Cell texts with words of different looks, given as a list of parts."""

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk

BOLD = {"fontweight": "bold"}
RED = {"color": "red"}
# parts whose looks change nothing: the text must stay as a plain one
SAME = {"alpha": 1.0}
LONG = "Ridership is divided into areas in the West"


@pytest.fixture(autouse=True)
def _close():
    yield
    plt.close("all")


def draw(backend="matplotlib", **kwargs):
    if backend == "blume":
        pytest.importorskip("blume")
    fig, ax = plt.subplots(figsize=(5, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"Name": ["one", "two"], "n": [1, 2]})
    kwargs = {"fontsize": 10, "backend": backend, **kwargs}
    return fig, mtk.table(data, ax=ax, **kwargs)


def pixels(fig):
    fig.canvas.draw()
    return np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)


def reds(fig):
    image = pixels(fig)
    return (image[..., 0] - image[..., 1:].max(axis=-1)) > 100


def same_look(text):
    """Return a text as parts that look like the plain text."""
    half = len(text) // 2
    return [(text[:half], SAME), text[half:]]


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
def test_a_part_has_its_own_colour(backend):
    fig, t = draw(backend)
    assert not reds(fig).any()
    t.loc[0, "Name"].set(text=[("Note:", RED), " all"])
    found = np.nonzero(reds(fig))
    box = t.loc[0, "Name"].get_window_extent()
    assert found[0].size
    assert box.x0 < found[1].min() <= found[1].max() < box.x1
    # the letters without the looks
    assert t.loc[0, "Name"].text == "Note: all"


@pytest.mark.parametrize("backend", ["matplotlib", "blume"])
@pytest.mark.parametrize(
    "props",
    [
        {},
        {"ha": "left"},
        {"ha": "right", "va": "top", "height": 3},
        {"wrap": True, "width": 8},
        {"wrap": True, "width": 8, "max_lines": 2},
        {"max_lines": 1, "width": 8},
        {"wrap": True, "width": 8, "va": "bottom", "ha": "left"},
    ],
)
def test_parts_take_the_room_of_a_plain_text(backend, props):
    boxes = []
    for text in (LONG, same_look(LONG)):
        fig, t = draw(backend)
        cell = t.loc[0, "Name"].set(text=text, **props)
        fig.canvas.draw()
        artist = t.backend.cell(*cell.positions[0]).get_text()
        renderer = fig.canvas.get_renderer()
        boxes.append(
            [
                cell.get_window_extent().extents,
                artist.get_window_extent(renderer).extents,
            ]
        )
    # the kit adds up the widths of the pieces, which matplotlib rounds to pixels
    np.testing.assert_allclose(boxes[0], boxes[1], atol=2.5)


def test_a_bold_part_widens_its_column():
    widths = []
    for text in ("Ridership", [("Ridership", BOLD)]):
        fig, t = draw()
        t.loc[0, "Name"].set(text=text)
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        cell = t.backend.cell(*t.loc[0, "Name"].positions[0])
        widths.append(cell._mtk_required_width(renderer))
    assert widths[1] > widths[0] + 2


def test_max_lines_cuts_parts_with_an_ellipsis_in_the_look_of_the_cut_word():
    fig, t = draw()
    cell = t.loc[0, "Name"].set(
        text=["Ridership ", ("is divided into areas in the West", RED)],
        max_lines=1,
        width=10,
    )
    fig.canvas.draw()
    artist = t.backend.cell(*cell.positions[0]).get_text()
    (line,) = artist.get_lines(fig.canvas.get_renderer())
    (_, first), (last, look) = line.parts
    assert first == {}
    assert last.endswith("\N{HORIZONTAL ELLIPSIS}")
    assert look == RED
    assert line.box.width <= cell.get_window_extent().width
    # the whole text stays
    assert cell.text == "Ridership is divided into areas in the West"


def test_a_footnote_mark_stands_after_the_last_part():
    fig, t = draw()
    cell = t.loc[0, "Name"].set(
        text=["Ridership is divided ", ("into areas", BOLD)],
        wrap=True,
        width=8,
        ha="left",
    )
    footnote = cell.add_footnote("a note")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    artist = t.backend.cell(*cell.positions[0]).get_text()
    last = artist.get_lines(renderer)[-1].box
    mark = footnote.marks[0].get_window_extent(renderer)
    assert len(artist.get_lines(renderer)) > 1
    assert last.x1 - 1 <= mark.x0 <= last.x1 + 4
    assert last.y0 < (mark.y0 + mark.y1) / 2 < last.y1 + 4


def test_a_label_over_several_columns_takes_parts():
    _, ax = plt.subplots()
    columns = pd.MultiIndex.from_tuples([("Group", "a"), ("Group", "b")])
    t = mtk.table(
        pd.DataFrame([[1, 2]], columns=columns), ax=ax, header=mtk.HeaderStyle()
    )
    assert not reds(ax.figure).any()
    t.header[0, :].set(text=[("Group", RED), " in %"])
    assert reds(ax.figure).any()
    assert t.header[0, :].texts == ["Group in %", "Group in %"]


def test_span_keeps_the_parts_of_its_first_cell():
    fig, t = draw()
    t.loc[0, "Name"].set(text=[("Note:", RED), " all"])
    t.loc[0, :].span()
    assert reds(fig).any()


def test_span_text_layer_and_frame_take_parts():
    fig, t = draw()
    t.loc[0, :].span([("Note:", RED), " all"])
    assert reds(fig).any()

    fig, t = draw()
    mtk.TextLayer(t.loc[0, "Name"], ["a\n", ("b", RED)], in_layout=True)
    low = t.loc[1, "Name"].get_window_extent().height
    assert reds(fig).any()
    assert t.loc[0, "Name"].get_window_extent().height > 1.5 * low

    fig, t = draw()
    t.frame.set_title([("Sales", RED), " in 2026"])
    assert reds(fig).any()


def test_decimals_align_with_a_mark_in_another_look():
    fig, t = draw()
    small = {"fontsize": 6}
    t.loc[0, "n"].set(text=["1.5", ("abc", small)])
    t.loc[1, "n"].set(text="10.5")
    t.loc[:, "n"].align_decimals()
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ends = []
    for row, tail in ((0, ".5" + "abc"), (1, ".5")):
        cell = t.backend.cell(*t.loc[row, "n"].positions[0])
        x1 = cell.get_text().get_window_extent(renderer).x1
        parts = [".5", ("abc", small)] if "abc" in tail else ".5"
        probe = type(cell.get_text())(0, 0, parts, fontsize=10)
        probe.set_figure(fig)
        ends.append(x1 - probe.get_window_extent(renderer).width)
    assert ends[0] == pytest.approx(ends[1], abs=1.5)


@pytest.mark.parametrize("text", [[("a", {"rotation": 90})], [("a",)], [3]])
def test_a_wrong_part_changes_nothing(text):
    _, t = draw()
    with pytest.raises((TypeError, ValueError)):
        t.loc[:, "Name"].set(facecolor="red", text=text)
    assert t.loc[:, "Name"].texts == ["one", "two"]
    face = t.backend.cell(*t.loc[0, "Name"].positions[0]).get_facecolor()
    assert face == mpl.colors.to_rgba("w")


def test_a_copy_of_the_text_refuses_parts():
    _, t = draw()
    t.loc[0, "n"].set(text=[("1", RED), " %"])
    with pytest.raises(ValueError, match="parts"):
        t.loc[:, "n"].icons([1.5], ["a", "b"], in_layout=True)


def test_plottable_refuses_parts():
    plottable = pytest.importorskip("plottable")
    _, ax = plt.subplots()
    t = mtk.Table.wrap(plottable.Table(pd.DataFrame({"a": [1]}), ax=ax))
    with pytest.raises(NotImplementedError, match="parts"):
        t.cells[1, 1].set(text=[("a", RED)])


def test_a_callable_can_return_parts():
    fig, t = draw()
    t.loc[:, "n"].set(text=lambda value: [(str(value), RED), " %"])
    assert t.loc[:, "n"].texts == ["1 %", "2 %"]
    assert reds(fig).any()


def test_a_saved_figure_has_the_parts_at_another_dpi(tmp_path):
    fig, t = draw()
    t.loc[0, "Name"].set(text=[("Ridership", RED), " is divided"], wrap=True, width=6)
    fig.savefig(tmp_path / "a.png", dpi=200)
    image = plt.imread(tmp_path / "a.png")[..., :3]
    assert ((image[..., 0] - image[..., 1:].max(axis=-1)) > 0.4).any()
    for name in ("a.pdf", "a.svg"):
        fig.savefig(tmp_path / name)
