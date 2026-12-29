"""The cards of the API page: which examples a public name gets."""

import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "docs" / "_minigallery.py"
spec = importlib.util.spec_from_file_location("_minigallery", PATH)
minigallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(minigallery)


def test_examples_that_name_a_verb_come_first():
    found = minigallery.find_examples("data_bars")
    assert found[0] == "../examples/cells/plot_3_marks_in_cells.py"
    assert len(found) <= minigallery.MOST


def test_a_name_no_example_uses_gets_no_cards():
    assert minigallery.find_examples("no_such_verb") == []
