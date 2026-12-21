"""`Selection.map`: a function per cell returns what to draw in it."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.offsetbox import HPacker, TextArea

import mpltablelayers as mtl


@pytest.fixture
def table():
    data = pd.DataFrame(
        {"Name": ["Oat bar (new)", "Rye loaf", None], "Units": [120, 85, 40]}
    )
    fig, ax = plt.subplots()
    ax.axis("off")
    t = mtl.table(data, ax=ax)
    yield t
    plt.close(fig)


def split(text):
    if pd.isna(text):
        return None
    main, _, rest = text.partition(" (")
    if not rest:
        return None
    return HPacker(children=[TextArea(main), TextArea("(" + rest)], sep=3)


def test_map_draws_content_where_the_function_returns_a_box(table):
    table.loc[:, "Name"].map(split)
    table.artist.figure.canvas.draw()
    content = [layer for layer in table.layers if isinstance(layer, mtl.LayerGroup)]
    (group,) = content
    # one box: "Oat bar (new)"; "Rye loaf" and the missing name give None
    assert len(group) == 1
    (layer,) = group
    assert isinstance(layer, mtl.CellContent)
    assert layer.selection.positions == ((1, 1),)
    # the content hides the cell text; the other cells keep theirs
    assert not table.backend.cell(1, 1).get_text().get_visible()
    assert table.backend.cell(2, 1).get_text().get_text() == "Rye loaf"


def test_map_returns_the_selection_so_calls_chain(table):
    sel = table.loc[:, "Name"]
    assert sel.map(split) is sel
    sel.map(split).shade()


def test_map_gives_the_function_the_data_value(table):
    seen = []
    table.loc[:, "Units"].map(lambda v: seen.append(v))
    assert seen == [120, 85, 40]
    assert all(isinstance(v, (int, np.integer)) for v in seen)


def test_map_passes_missing_values_unless_told_as_series_map(table):
    seen = []
    names = table.loc[:, "Name"]
    names.map(lambda v: seen.append(v))
    assert seen[:2] == ["Oat bar (new)", "Rye loaf"]
    assert len(seen) == 3
    assert pd.isna(seen[2])
    seen.clear()
    names.map(lambda v: seen.append(v), na_action="ignore")
    assert seen == ["Oat bar (new)", "Rye loaf"]


def test_map_raises_for_a_result_that_is_not_a_box(table):
    with pytest.raises(TypeError, match="offsetbox"):
        table.loc[:, "Name"].map(lambda v: "text")


def test_map_raises_for_an_unknown_na_action(table):
    with pytest.raises(ValueError, match="na_action"):
        table.loc[:, "Name"].map(split, na_action="drop")


def test_map_is_a_method_only():
    # `mtl.map` would shadow the builtin on `from mpltablelayers import *`
    assert not hasattr(mtl, "map")
    assert "map" not in mtl.__all__


def test_map_gives_label_cells_their_labels():
    data = pd.DataFrame({"Units": [120, 85]}, index=["Oat bar (new)", "Rye loaf"])
    fig, ax = plt.subplots()
    t = mtl.table(data, ax=ax)
    seen = []
    t.labels[:].map(lambda v: seen.append(v))
    assert seen == ["Oat bar (new)", "Rye loaf"]
    t.labels[:].map(split)
    (group,) = [g for g in t.layers if isinstance(g, mtl.LayerGroup)]
    assert [layer.selection.positions for layer in group] == [((1, 0),)]
    plt.close(fig)


# map(pass_cell=True)


def test_pass_cell_gives_the_function_each_cell(table):
    seen = []
    sel = table.loc[:, "Units"]
    result = sel.map(lambda cell: seen.append(cell), pass_cell=True)
    assert result is sel
    assert all(isinstance(cell, mtl.Selection) for cell in seen)
    assert [cell.positions for cell in seen] == [((1, 2),), ((2, 2),), ((3, 2),)]
    assert [cell.value for cell in seen] == [120, 85, 40]


def test_pass_cell_can_colour_a_missing_cell(table):
    def mark(cell):
        if pd.isna(cell.value):
            cell.set(facecolor="red")

    names = table.loc[:, "Name"]
    names.map(mark, na_action="ignore", pass_cell=True)
    assert table.backend.cell(3, 1).get_facecolor() != (1.0, 0.0, 0.0, 1.0)
    names.map(mark, pass_cell=True)
    assert table.backend.cell(3, 1).get_facecolor() == (1.0, 0.0, 0.0, 1.0)


def test_pass_cell_styles_and_adds_content_in_one_function(table):
    def show(cell):
        if cell.value < 100:
            cell.set(facecolor="red").outline()
        else:
            cell.add_content(TextArea("many"))

    table.loc[:, "Units"].map(show, pass_cell=True)
    table.artist.figure.canvas.draw()
    faces = [table.backend.cell(row, 2).get_facecolor() for row in (1, 2, 3)]
    assert faces[1] == faces[2] == (1.0, 0.0, 0.0, 1.0)
    assert faces[0] != faces[1]
    assert len(table.layers["outline"]) == 2
    (content,) = table.layers["add_content"]
    assert content.selection.positions == ((1, 2),)


def test_pass_cell_draws_a_box_and_ignores_what_verbs_return(table):
    units = table.loc[:, "Units"]
    units.map(lambda cell: cell.bold(), pass_cell=True)  # a selection
    units.map(lambda cell: cell.add_axes().plot([1, 2]), pass_cell=True)  # a list
    assert "map" not in table.layers.labels
    units.map(lambda cell: TextArea(str(cell.value)), pass_cell=True)
    (group,) = table.layers["map"]
    assert len(group) == 3


@pytest.mark.parametrize(
    ("pass_cell", "hint"), [(False, "pass_cell=True"), (True, r"cell\.set")]
)
def test_map_raises_for_a_dict(table, pass_cell, hint):
    with pytest.raises(TypeError, match=hint):
        table.loc[:, "Units"].map(lambda x: {"color": "red"}, pass_cell=pass_cell)


# add_content


def test_add_content_draws_the_box_and_returns_its_layer(table):
    layer = table.loc[0, "Name"].add_content(TextArea("Oats"), alpha=0.5)
    assert isinstance(layer, mtl.CellContent)
    assert layer.artist.get_alpha() == 0.5
    assert layer.get_in_layout()
    assert list(table.layers["add_content"]) == [layer]
    assert not table.backend.cell(1, 1).get_text().get_visible()
    layer.remove()
    assert table.backend.cell(1, 1).get_text().get_visible()


def test_add_content_takes_the_options_of_cell_content(table):
    layer = mtl.add_content(
        table.loc[0, "Name"], TextArea("x"), xy=(1, 1), fontsize=20, in_layout=False
    )
    assert layer.artist.xy == (1, 1)
    assert layer.box.get_children()[0].get_fontsize() == 20
    assert not layer.get_in_layout()


def test_add_content_takes_no_per(table):
    with pytest.raises(TypeError, match="per"):
        table.loc[:, "Name"].add_content(TextArea("x"), per="cell")


# apply


@pytest.fixture
def grid():
    data = pd.DataFrame({"a": [1, 5], "b": [30, 20]}, index=["x", "y"])
    fig, ax = plt.subplots()
    yield mtl.table(data, ax=ax)
    plt.close(fig)


@pytest.mark.parametrize(
    ("axis", "expected"),
    [
        (0, [[1, 5], [30, 20]]),
        ("index", [[1, 5], [30, 20]]),
        (1, [[1, 30], [5, 20]]),
        ("columns", [[1, 30], [5, 20]]),
        (None, [[1, 30, 5, 20]]),
    ],
)
def test_apply_gives_the_parts_by_axis_as_styler_apply(grid, axis, expected):
    seen = []
    sel = grid.loc[:, :]
    assert sel.apply(lambda part: seen.append(part), axis=axis) is sel
    assert all(isinstance(part, mtl.Selection) for part in seen)
    assert [sorted(part.values) for part in seen] == [sorted(v) for v in expected]


def test_apply_goes_by_column_by_default(grid):
    seen = []
    grid.loc[:, :].apply(lambda part: seen.append(part.values))
    assert seen == [[1, 5], [30, 20]]


def test_apply_keeps_only_the_selected_cells_of_each_part(grid):
    # the cells of at least 5: y of "a", both of "b"
    seen = []
    grid.loc[:, :].where(lambda d: d >= 5).apply(lambda col: seen.append(col.values))
    assert seen == [[5], [30, 20]]


def test_apply_passes_keywords_to_a_verb(grid):
    # each column has its own scale: the largest value of each fills the bar
    grid.loc[:, :].apply(mtl.data_bars, height=0.5)
    groups = grid.layers["data_bars"]
    assert len(groups) == 2
    widths = [[bar.artist.get_width() for bar in group["bars"]] for group in groups]
    assert widths[0] == pytest.approx([1 / 5, 1])
    assert widths[1] == pytest.approx([1, 20 / 30])
    assert groups[0]["bars"][0].artist.get_height() == 0.5


@pytest.mark.parametrize("axis", [0, 1, None])
def test_apply_does_not_call_on_an_empty_selection(grid, axis):
    seen = []
    empty = grid.loc[:, :].where(lambda d: d > 100)
    empty.apply(lambda part: seen.append(part), axis=axis)
    assert seen == []


@pytest.mark.parametrize("axis", [2, "rows", [0]])
def test_apply_raises_for_an_unknown_axis(grid, axis):
    with pytest.raises(ValueError, match="axis"):
        grid.loc[:, :].apply(print, axis=axis)


@pytest.mark.parametrize("result", [{"color": "red"}, TextArea("x")])
def test_apply_raises_for_a_result_that_would_be_lost(grid, result):
    with pytest.raises(TypeError, match=r"part\.set"):
        grid.loc[:, :].apply(lambda part: result)
