"""Tests for what the verbs return: plain verbs the selection, add_* what they add."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from matplotlib.axes import Axes

import mpltablelayers as mtl

matplotlib.use("Agg")


@pytest.fixture
def t():
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"a": [1, -2], "b": [3, 4]}, index=["x", "y"])
    table = mtl.table(data, ax=ax, bbox=(0, 0, 1, 1))
    fig.canvas.draw()
    yield table
    plt.close(fig)


# Plain verbs return the selection, so they chain


def test_verbs_chain_on_the_selection(t):
    sel = t.loc[:, :]
    result = (
        sel.shade()
        .outline()
        .rule("below")
        .heat()
        .annotate("n")
        .data_bars()
        .icons([0], ["o", "+"])
        .delta_arrows()
        .highlight_max()
        .highlight_min()
        .highlight_between(left=0, right=5)
        .highlight_null()
    )
    assert result is sel
    assert [layer.label for layer in t.layers] == [
        "shade",
        "outline",
        "rule",
        "heat",
        "annotate",
        "data_bars",
        "icons",
        "delta_arrows",
        "highlight_max",
        "highlight_min",
        "highlight_between",
        "highlight_null",
    ]


def test_functions_return_the_selection_too(t):
    sel = t.loc["x", :]
    assert mtl.shade(sel) is sel
    assert mtl.outline(sel, per="cell") is sel
    assert mtl.rule(sel) is sel
    assert mtl.heat(sel) is sel
    assert mtl.annotate(sel, "n") is sel
    assert mtl.span(t.cells[0, 1:3]) is not None
    assert isinstance(mtl.span(t.cells[0, 1:3]), mtl.Selection)
    assert mtl.map_cells(mtl.PatchLayer, sel) is sel


def test_span_and_images_return_the_selection(t):
    sel = t.cells[0, 1:3]
    assert sel.span("ab") is sel
    body = t.loc[:, "a"]
    assert body.images(lambda v: np.zeros((2, 2, 3))) is body


def test_a_split_verb_still_groups_its_parts(t):
    sel = t.loc[:, :]
    sel.shade(per="cell")
    group = t.layers["shade"][-1]
    assert isinstance(group, mtl.LayerGroup)
    assert len(group) == 4


# add_* verbs return what they add


def test_add_axes_verbs_return_axes(t):
    assert isinstance(t.loc["x", "a"].add_axes(), Axes)
    assert isinstance(t.loc["x", :].add_row_axes(), Axes)
    assert isinstance(t.loc[:, "a"].add_column_axes(), Axes)


def test_add_layer_verbs_return_their_layer(t):
    bracket = t.loc[:, "b"].add_bracket("right")
    assert isinstance(bracket, mtl.Layer)
    assert bracket.label == "add_bracket"
    badge = t.loc["x", "a"].add_badge("new")
    assert isinstance(badge, mtl.Layer)
    assert badge.label == "add_badge"
    footnote = t.loc["x", "a"].add_footnote("Estimate.")
    assert isinstance(footnote, mtl.Layer)
    key = t.labels[:].add_color_key(["red", "blue"])
    assert isinstance(key, mtl.Layer)
    chart = t.artist.figure.add_axes((0.5, 0, 0.5, 0.5))
    connection = t.loc["x", "a"].add_connection((0, 0), chart)
    assert isinstance(connection, mtl.LinkLayer)
    assert connection.label == "add_connection"


# Selection.layers: the layers that overlap the cells


def test_selection_layers_overlap(t):
    t.loc["x", :].shade()
    t.loc[:, "a"].outline()
    t.loc["y", "b"].rule()
    labels = [layer.label for layer in t.loc["x", "a"].layers]
    assert labels == ["shade", "outline"]
    labels = [layer.label for layer in t.loc["y", :].layers]
    assert labels == ["outline", "rule"]
    assert len(t.loc["y", "b"].layers["shade"]) == 0


def test_selection_layers_is_a_view(t):
    t.loc["x", :].shade()
    view = t.loc["x", "a"].layers
    assert isinstance(view, mtl.LayerGroup)
    assert all(layer.parent is t.layers for layer in view)
    with pytest.raises(TypeError):
        view.add(mtl.Layer(t.loc["x", "a"], []))


def test_remove_through_selection_layers(t):
    sel = t.loc["x", :].shade().outline()
    t.loc["y", :].rule()
    sel.layers.remove()
    assert t.layers.labels == ["rule"]
    assert len(t.artists) == len([a for a in t.artists if a.get_figure(root=False)])
    assert sel.layers.labels == []


def test_heat_mappable_through_selection_layers(t):
    sel = t.loc[:, :].heat()
    assert sel.layers["heat"][-1].mappable is not None


# heat(colorbar=)


def test_heat_colorbar_adds_one_axes(t):
    fig = t.artist.figure
    before = len(fig.axes)
    sel = t.loc[:, :].heat(colorbar=True)
    assert len(fig.axes) == before + 1
    mappable = sel.layers["heat"][-1].mappable
    assert mappable.colorbar is not None
    assert mappable.colorbar.ax is fig.axes[-1]


def test_heat_colorbar_takes_colorbar_kwargs(t):
    sel = t.loc[:, :].heat(colorbar={"label": "value", "orientation": "horizontal"})
    bar = sel.layers["heat"][-1].mappable.colorbar
    assert bar.orientation == "horizontal"
    assert bar.ax.get_xlabel() == "value"


def test_heat_without_colorbar_adds_no_axes(t):
    fig = t.artist.figure
    before = len(fig.axes)
    t.loc[:, :].heat()
    assert len(fig.axes) == before


def test_heat_colorbar_needs_one_scale(t):
    with pytest.raises(ValueError, match="colorbar"):
        t.loc[:, :].heat(by="row", colorbar=True)
