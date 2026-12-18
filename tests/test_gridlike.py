"""The selectors run on any grid with the members of `GridLike`, not only TableSpec.

The stand-in below is plain dataclasses with strings for the regions. It
describes the example table of tests/test_spec.py by hand.
"""

from dataclasses import dataclass

import pandas as pd
import pytest

import mpltablelayers
from mpltablelayers._select import gridlike, keys
from mpltablelayers._select.cells import Cells
from mpltablelayers._select.spec import TableSpec
from tests.layouts import example_frame, example_layouts


@dataclass
class Track:
    region: str
    pos: int


@dataclass
class Grid:
    index: pd.Index
    columns: pd.Index
    drawn_rows: list[Track]
    drawn_cols: list[Track]
    title_labels: list[str]


def _grid() -> Grid:
    frame = example_frame()
    rows = [
        Track("header", 0),
        Track("header", 1),
        Track("title", 0),
        Track("body", 0),
        Track("body", 1),
        Track("empty", 2),
        Track("title", 2),
        Track("body", 2),
        Track("body", 3),
    ]
    cols = [
        Track("label", 0),
        Track("body", 0),
        Track("body", 1),
        Track("empty", 2),
        Track("body", 2),
    ]
    return Grid(frame.index, frame.columns, rows, cols, ["Top", "Mid"])


@pytest.fixture
def grid():
    return _grid()


@pytest.fixture
def spec():
    header, rows = example_layouts()
    return TableSpec.from_frame(
        example_frame(), header=header, rows=rows, empty_cols=[2]
    )


def test_both_satisfy_the_protocol(grid, spec):
    assert isinstance(grid, gridlike.GridLike)
    assert isinstance(spec, gridlike.GridLike)


def test_spec_title_labels(spec):
    # the title rows were given as [(2, "Mid"), (0, "Top")]: drawn order from the top
    assert spec.title_labels == ("Top", "Mid")


def test_free_functions(grid, spec):
    for g in (grid, spec):
        assert gridlike.shape(g) == (9, 5)
        assert gridlike.n_header(g) == 2
        assert gridlike.n_label_cols(g) == 1
        assert gridlike.header_row(g, 1) == 1
        assert gridlike.label_col(g, 0) == 0
        assert [gridlike.drawn_row(g, r) for r in range(4)] == [3, 4, 7, 8]
        assert [gridlike.drawn_col(g, c) for c in range(3)] == [1, 2, 4]
        assert gridlike.drawn_row(g, -1) == 8
        assert gridlike.region(g, 6, 3) == ("title", "empty")
        assert gridlike.data_key(g, 7, 4) == ("B", ("2026", "Q1"))
        assert gridlike.data_key(g, 2, 1) is None
        assert gridlike.title_rows(g) == [2, 6]
        assert gridlike.empty_rows(g) == [5]
    with pytest.raises(IndexError, match="data row 4"):
        gridlike.drawn_row(grid, 4)
    with pytest.raises(IndexError, match="header level 2"):
        gridlike.header_row(grid, 2)


def test_header_row_when_header_is_not_on_top():
    # a grid may draw its header rows anywhere: the track, not the order, decides
    rows = [Track("body", 0), Track("header", 0)]
    cols = [Track("body", 0)]
    grid = Grid(pd.Index(["a"]), pd.Index(["x"]), rows, cols, [])
    assert gridlike.header_row(grid, 0) == 1
    assert keys.header(grid, 0).positions == ((1, 0),)


CASES = [
    (keys.loc, "B"),
    (keys.loc, (slice(None), "2025")),
    (keys.loc, (lambda d: d[("2025", "Q1")] > 3, ("2026", "Q1"))),
    (keys.loc, ("C", ("2025", "Q2"))),
    (keys.iloc, (slice(1, 3), 0)),
    (keys.cells, (slice(0, 3), slice(None))),
    (keys.header, (0, slice(None))),
    (keys.header, (1, "2025")),
    (keys.labels, "B"),
    (keys.labels, ("C", 0)),
    (keys.rows, ["A", "C"]),
    (keys.rows, lambda d: d[("2026", "Q1")] > 5),
    (keys.titles, "Mid"),
    (keys.titles, slice(None)),
]


@pytest.mark.parametrize(("select", "key"), CASES)
def test_selectors_match_the_spec(grid, spec, select, key):
    data = example_frame()
    on_grid = select(grid, key, data=data)
    on_spec = select(spec, key, data=data)
    assert on_grid.positions == on_spec.positions
    assert on_grid.positions


def test_body_indexer_and_cells_methods(grid, spec):
    data = example_frame()
    assert keys.body(grid).positions == keys.body(spec).positions
    found = keys.Indexer(grid, keys.loc, data=data)[:, ("2025", "Q1")]
    assert isinstance(found, Cells)
    assert found.rects() == ((3, 5, 1, 2), (7, 9, 1, 2))
    assert len(found.blocks()) == 1
    assert found.keys()[0] == ("A", ("2025", "Q1"))
    assert found.where(lambda d: d > 4, data).positions == ((7, 1), (8, 1))
    assert (found | keys.header(grid, 0)).positions[-1] == (0, 4)


def test_public_names():
    assert mpltablelayers.Cells is Cells
    assert mpltablelayers.GridLike is gridlike.GridLike
    assert mpltablelayers.TableSpec is TableSpec
