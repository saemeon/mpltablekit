"""The first draw and the first layout already see every mark and note in place."""

import io

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk

matplotlib.use("Agg")

LONG = " ".join(["word"] * 40)


@pytest.fixture(autouse=True)
def close():
    yield
    plt.close("all")


def _table(note=None, mark=None, layout=None):
    # 500 x 300 px
    fig, ax = plt.subplots(figsize=(5, 3), dpi=100, layout=layout)
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1), fontsize=10)
    if mark:
        t.loc["y", "b"].add_footnote(mark)
    if note:
        t.frame.add_note(note)
    return fig, t


def test_tight_layout_before_a_draw_leaves_no_strip_beside_a_marked_table():
    # the pad of tight_layout is 1.08 x 10 pt = 15 px
    fig, t = _table(mark="A note.")
    fig.tight_layout()
    fig.canvas.draw()
    assert t.cells[:, :].get_window_extent().x0 == pytest.approx(15, abs=0.5)


@pytest.mark.parametrize("layout", [None, "constrained"])
def test_a_file_saved_at_once_is_that_of_a_later_draw(layout):
    pictures = []
    for draws in (0, 2):
        fig, _ = _table(mark="A note.", layout=layout)
        for _ in range(draws):
            fig.canvas.draw()
        file = io.BytesIO()
        fig.savefig(file, format="png")
        file.seek(0)
        pictures.append(plt.imread(file))
    np.testing.assert_array_equal(*pictures)


def test_a_note_is_wrapped_before_the_first_layout():
    fig, t = _table(note=LONG)
    table = t.cells[:, :].get_window_extent()
    box = fig.axes[0].get_tightbbox(fig.canvas.get_renderer())
    assert box.x1 <= table.x1 + 1
    assert box.y0 < table.y0 - 40  # several lines below the table
