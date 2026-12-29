"""Tests for the table frame: order of the texts around the grid, and wrapping."""

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import mpltablekit as mtk

matplotlib.use("Agg")

# Figure 4 x 3 in at 100 dpi; the table fills the middle third of the height
# and half the width: 200 px wide, from y = 100 px to 200 px.
PT = 100 / 72
LONG = " ".join(["word"] * 40)


@pytest.fixture
def drawn():
    fig = plt.figure(figsize=(4, 3), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]}, index=["x", "y"])
    t = mtk.table(data, ax=ax, bbox=(0.25, 1 / 3, 0.5, 1 / 3), fontsize=10)
    fig.canvas.draw()
    yield t, fig
    plt.close(fig)


def _box(text, fig):
    fig.canvas.draw()
    return text.get_window_extent()


def _table_box(t, fig):
    fig.canvas.draw()
    return t.cells[:, :].get_window_extent()


def test_frame_is_one_per_table(drawn):
    t, _ = drawn
    assert t.frame is t.frame
    assert isinstance(t.frame, mtk.Frame)
    assert t.frame.table is t


def test_title_sits_above_the_table_bold_and_left(drawn):
    t, fig = drawn
    layer = t.frame.set_title("Sales")
    text = layer.artist
    assert (text.get_fontweight(), text.get_ha()) == ("bold", "left")
    assert text.get_fontsize() == pytest.approx(12)  # "large" of 10 pt
    box, table = _box(text, fig), _table_box(t, fig)
    np.testing.assert_allclose(box.y0, table.y1 + 4 * PT, atol=1e-6)
    np.testing.assert_allclose(box.x0, table.x0, atol=1)
    assert t.frame.title is layer
    assert layer.label == "title"


def test_title_is_above_the_notes_above(drawn):
    t, fig = drawn
    title = t.frame.set_title("Sales")
    note = t.frame.add_note("In EUR.", side="above", pad=2)
    table = _table_box(t, fig)
    note_box = _box(note.artist, fig)
    np.testing.assert_allclose(note_box.y0, table.y1 + 2 * PT, atol=1e-6)
    np.testing.assert_allclose(
        _box(title.artist, fig).y0, note_box.y1 + 4 * PT, atol=1e-6
    )


def test_two_notes_above_do_not_overlap(drawn):
    t, fig = drawn
    first = t.add_note("first", side="above")
    second = t.add_note("second", side="above")
    np.testing.assert_allclose(
        _box(second.artist, fig).y0, _box(first.artist, fig).y1 + 4 * PT, atol=1e-6
    )


def test_source_is_last_whenever_it_was_set(drawn):
    # notes and the footnote list keep the order added; the source goes last
    t, fig = drawn
    source = t.frame.set_source("Source: made up.")
    note = t.frame.add_note("Rounded.")
    marks = t.loc["x", "a"].add_footnote("Estimate.")
    note_box = _box(note.artist, fig)
    list_box = _box(marks.notes, fig)
    source_box = _box(source.artist, fig)
    np.testing.assert_allclose(note_box.y1, _table_box(t, fig).y0 - 4 * PT, atol=1e-6)
    np.testing.assert_allclose(list_box.y1, note_box.y0 - 4 * PT, atol=1e-6)
    np.testing.assert_allclose(source_box.y1, list_box.y0 - 4 * PT, atol=1e-6)


def test_frame_reaches_notes_and_footnote_list(drawn):
    t, _ = drawn
    assert t.frame.footnotes is None
    old = t.add_note("Old note.")
    new = t.frame.add_note("New note.", side="above")
    marks = t.loc["x", "a"].add_footnote("Estimate.")
    assert t.frame.notes == [old, new]
    assert t.frame.footnotes is not None
    assert t.frame.footnotes.artist is marks.notes


def test_set_title_replaces_and_none_removes(drawn):
    t, _ = drawn
    first = t.frame.set_title("First")
    second = t.frame.set_title("Second")
    assert first.artists == []
    assert t.frame.title is second
    assert list(t.layers["title"]) == [second]
    text = second.artist
    assert t.frame.set_title(None) is None
    assert t.frame.title is None
    assert text not in t.artists


def test_set_source_replaces(drawn):
    t, _ = drawn
    t.frame.set_source("A")
    layer = t.frame.set_source("B")
    assert t.frame.source is layer
    assert len(t.layers["source"]) == 1


def test_bad_loc_keeps_the_old_title(drawn):
    t, _ = drawn
    layer = t.frame.set_title("Sales")
    with pytest.raises(ValueError, match="loc"):
        t.frame.set_title("Other", loc="middle")
    assert t.frame.title is layer


def test_bad_side_raises(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="side"):
        t.frame.add_note("x", side="left")


def test_repr_names_the_parts(drawn):
    t, _ = drawn
    t.frame.set_title("Sales")
    t.frame.set_source("Source: made up.")
    assert repr(t.frame) == "Frame(title='Sales', source='Source: made up.')"


# Wrapping at the table width


def _lines(text):
    """Return the lines of a text as drawn; its string stays as given."""
    return text._get_wrapped_text().split("\n")


def test_long_note_wraps_at_the_table_width(drawn):
    t, fig = drawn
    note = t.frame.add_note(LONG)
    box, table = _box(note.artist, fig), _table_box(t, fig)
    lines = _lines(note.artist)
    assert len(lines) > 1
    assert " ".join(lines) == LONG
    assert box.width <= table.width + 1
    # greedy: each line is as full as it can be
    assert box.width > table.width - 40


def test_wrap_follows_the_table_width(drawn):
    t, fig = drawn
    note = t.frame.add_note(LONG)
    _box(note.artist, fig)
    narrow = len(_lines(note.artist))
    fig.set_size_inches(8, 3)
    _box(note.artist, fig)
    assert len(_lines(note.artist)) < narrow


def test_extent_before_draw_is_wrapped(drawn):
    # tight_layout measures the axes, and with it the frame, before the next draw
    t, fig = drawn
    note = t.frame.add_note(LONG)
    one_line = t.frame.add_note("word")
    fig.axes[0].get_tightbbox()
    assert (
        note.artist.get_window_extent().height
        > 3 * one_line.artist.get_window_extent().height
    )
    assert note.artist.get_window_extent().width <= _table_box(t, fig).width + 1


def test_line_breaks_stay_and_short_texts_do_not_wrap(drawn):
    t, fig = drawn
    note = t.frame.add_note("one\ntwo")
    _box(note.artist, fig)
    assert _lines(note.artist) == ["one", "two"]


def test_wrap_false_and_plain_add_note_do_not_wrap(drawn):
    t, fig = drawn
    off = t.frame.add_note(LONG, wrap=False)
    plain = t.add_note(LONG)
    _box(off.artist, fig)
    assert _lines(off.artist) == [LONG]
    assert _lines(plain.artist) == [LONG]


def test_set_text_later_wraps_the_new_text(drawn):
    t, fig = drawn
    note = t.frame.add_note("short")
    note.artist.set_text(LONG)
    _box(note.artist, fig)
    assert " ".join(_lines(note.artist)) == LONG
    assert len(_lines(note.artist)) > 1


def test_title_wraps_only_when_asked(drawn):
    t, fig = drawn
    plain = t.frame.set_title(LONG)
    _box(plain.artist, fig)
    assert _lines(plain.artist) == [LONG]
    wrapped = t.frame.set_title(LONG, wrap=True)
    _box(wrapped.artist, fig)
    assert len(_lines(wrapped.artist)) > 1


def test_tight_layout_twice_fits_a_table_that_grew():
    # the first tight_layout measures the note at the narrow table (two lines),
    # the second at the grown one (one line): then the note ends at the layout
    # pad, 1.08 x 10 pt = 15 px above the figure's bottom edge
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    ax.axis("off")
    data = pd.DataFrame({"a": [1.0, 2.0]}, index=["x", "y"])
    t = mtk.table(data, ax=ax, bbox=(0, 0, 1, 1))
    note = t.frame.add_note(" ".join(["word"] * 10))
    fig.tight_layout()
    fig.tight_layout()
    fig.canvas.draw()
    assert len(_lines(note.artist)) == 1
    assert note.artist.get_window_extent().y0 == pytest.approx(15, abs=0.5)
    plt.close(fig)


def test_footnote_list_wraps(drawn):
    t, fig = drawn
    marks = t.loc["x", "a"].add_footnote(LONG)
    box = _box(marks.notes, fig)
    assert len(_lines(marks.notes)) > 1
    assert box.width <= _table_box(t, fig).width + 1


def test_table_delegate_is_documented():
    assert "frame" in mtk.Table.frame.__doc__.lower()


# ---- subtitle and caption


def _order(t, fig, *layers):
    fig.canvas.draw()
    return [layer.artist.get_window_extent() for layer in layers]


def test_subtitle_stands_between_title_and_notes(drawn):
    t, fig = drawn
    sub = t.frame.set_subtitle("thousands")
    note = t.frame.add_note("a note", side="above")
    title = t.frame.set_title("Sales")
    boxes = _order(t, fig, note, sub, title)
    table = _table_box(t, fig)
    assert table.y1 < boxes[0].y0 < boxes[0].y1 < boxes[1].y0
    assert boxes[1].y1 < boxes[2].y0
    assert t.frame.subtitle is sub
    assert "subtitle='thousands'" in repr(t.frame)


@pytest.mark.parametrize("subtitle_first", [True, False])
def test_caption_stands_right_below_the_table_with_its_subtitle(drawn, subtitle_first):
    t, fig = drawn
    source = t.frame.set_source("made up")
    note = t.frame.add_note("a note")
    if subtitle_first:
        sub = t.frame.set_subtitle("thousands")
        title = t.frame.set_title("Table 1", side="below")
    else:
        title = t.frame.set_title("Table 1", side="below")
        sub = t.frame.set_subtitle("thousands")
    boxes = _order(t, fig, title, sub, note, source)
    np.testing.assert_allclose(boxes[0].y1, _table_box(t, fig).y0 - 4 * PT, atol=1e-6)
    for upper, lower in zip(boxes, boxes[1:], strict=False):
        assert lower.y1 < upper.y0
    # back above: the subtitle goes along
    title = t.frame.set_title("Table 1")
    above = _order(t, fig, sub, title)
    assert _table_box(t, fig).y1 < above[0].y0 < above[0].y1 < above[1].y0


def test_set_title_refuses_an_unknown_side(drawn):
    t, _ = drawn
    with pytest.raises(ValueError, match="side 'left'"):
        t.frame.set_title("Sales", side="left")


def test_subtitle_none_removes_it(drawn):
    t, _ = drawn
    t.frame.set_subtitle("thousands")
    assert t.frame.set_subtitle(None) is None
    assert t.frame.subtitle is None


def test_an_empty_text_takes_no_room(drawn):
    t, fig = drawn
    t.frame.set_source("")
    t.frame.add_note("")
    box = fig.axes[0].get_tightbbox()
    np.testing.assert_allclose(box.extents, fig.axes[0].bbox.extents)


def test_a_removed_artist_takes_no_room():
    fig, ax = plt.subplots()
    t = mtk.table(pd.DataFrame({"a": [1]}), ax=ax)
    fig.canvas.draw()
    before = ax.get_tightbbox().y1
    t.frame.set_title("Title", pad=200)  # out of the axes
    fig.canvas.draw()
    assert ax.get_tightbbox().y1 > before + 10
    t.frame.title.artist.remove()
    fig.canvas.draw()
    assert ax.get_tightbbox().y1 == pytest.approx(before)
