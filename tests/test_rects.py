"""Tests for `Cells.rects`: exact, disjoint rectangles on the drawn grid.

The example table is the one of tests/test_spec.py: 9 drawn rows (2 header, a
title row at 2, body 3 and 4, an empty row at 5, a title row at 6, body 7 and
8) and 5 drawn columns (a label column, body 1 and 2, an empty column at 3,
body 4).
"""

import numpy as np
import pandas as pd
import pytest

from mpltablelayers._select import keys
from mpltablelayers._select.cells import Cells
from mpltablelayers._select.spec import TableSpec
from tests.layouts import HeaderLayout, example_frame, example_layouts


@pytest.fixture
def spec():
    header, rows = example_layouts()
    return TableSpec.from_frame(
        example_frame(), header=header, rows=rows, empty_cols=[2]
    )


def test_rectangle_is_one_rect(spec):
    assert keys.cells(spec, (slice(0, 2), slice(1, 3))).rects() == ((0, 2, 1, 3),)


def test_empty_selection_has_no_rect(spec):
    assert Cells(spec, ()).rects() == ()


def test_gaps(spec):
    positions = ((0, 0), (0, 2), (1, 0), (1, 1), (1, 2))
    rects = Cells(spec, positions).rects()
    assert rects == ((0, 2, 0, 1), (0, 2, 2, 3), (1, 2, 1, 2))


def test_order_is_row_major_of_top_left_cell(spec):
    # given bottom-up and right to left: the order of the result does not follow it
    positions = ((8, 4), (3, 1))
    assert Cells(spec, positions).rects() == ((3, 4, 1, 2), (8, 9, 4, 5))


def test_body_splits_at_inserted_rows_and_columns(spec):
    # blocks() joins across the empty column and the title row; rects() does not
    rects = keys.body(spec).rects()
    assert rects == ((3, 5, 1, 3), (3, 5, 4, 5), (7, 9, 1, 3), (7, 9, 4, 5))
    assert len(keys.body(spec).blocks()) == 1


def test_selection_across_a_title_row(spec):
    # a column through the title row at 2 and the body rows 3 and 4
    assert keys.cells(spec, (slice(2, 5), 1)).rects() == ((2, 5, 1, 2),)
    # the column of one data column: the title and empty rows are not selected
    column = keys.loc(spec, (slice(None), ("2025", "Q1")))
    assert column.rects() == ((3, 5, 1, 2), (7, 9, 1, 2))


def test_whole_title_row(spec):
    assert keys.titles(spec, "Mid").rects() == ((6, 7, 0, 5),)


def test_multiindex_rows():
    index = pd.MultiIndex.from_tuples([("x", 1), ("x", 2), ("y", 1)])
    data = pd.DataFrame([[1, 2], [3, 4], [5, 6]], index=index, columns=["a", "b"])
    header = HeaderLayout(texts=[["a", "b"]])
    spec = TableSpec.from_frame(data, header=header)
    assert keys.loc(spec, "x").rects() == ((1, 3, 0, 2),)
    found = keys.loc(spec, ([("x", 1), ("y", 1)], "b"))
    assert found.rects() == ((1, 2, 1, 2), (3, 4, 1, 2))


def _specs():
    header, rows = example_layouts()
    frame = example_frame()
    yield TableSpec.from_frame(frame, header=header, rows=rows, empty_cols=[2])
    yield TableSpec.from_frame(frame, rows=rows, empty_cols=[0, 3, 3])
    yield TableSpec.from_frame(frame.iloc[:1, :1])
    yield TableSpec.from_frame(frame, header=header, label_cols=2)


@pytest.mark.parametrize("spec", list(_specs()))
def test_random_selections(spec):
    rng = np.random.default_rng(20261218)
    n_rows, n_cols = spec.shape
    every = [(r, c) for r in range(n_rows) for c in range(n_cols)]
    for _ in range(300):
        share = rng.uniform(0, 1)
        picked = [p for p in every if rng.uniform() < share]
        order = rng.permutation(len(picked))
        positions = tuple(picked[i] for i in order)
        rects = Cells(spec, positions).rects()
        covered = [
            (r, c)
            for r0, r1, c0, c1 in rects
            for r in range(r0, r1)
            for c in range(c0, c1)
        ]
        assert set(covered) == set(positions)
        assert len(covered) == len(set(covered)), "rectangles overlap"
        assert all(
            0 <= r0 < r1 <= n_rows and 0 <= c0 < c1 <= n_cols
            for r0, r1, c0, c1 in rects
        )
        tops = [(r0, c0) for r0, _, c0, _ in rects]
        assert tops == sorted(tops)
        assert all(isinstance(v, int) for rect in rects for v in rect)
