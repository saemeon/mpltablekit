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
    main, _, rest = text.partition(" (")
    if not rest:
        return None
    return HPacker(children=[TextArea(main), TextArea("(" + rest)], sep=3)


def test_map_draws_content_where_the_function_returns_a_box(table):
    result = table.loc[:, "Name"].map(split)
    table.artist.figure.canvas.draw()
    content = [layer for layer in table.layers if isinstance(layer, mtl.LayerGroup)]
    (group,) = content
    # one box: "Oat bar (new)"; "Rye loaf" gives None; the missing name is skipped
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


def test_map_na_action_none_passes_missing_values(table):
    seen = []
    table.loc[:, "Name"].map(lambda v: seen.append(v), na_action=None)
    assert seen[:2] == ["Oat bar (new)", "Rye loaf"]
    assert seen[2] is None or pd.isna(seen[2])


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
