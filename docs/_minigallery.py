"""Sphinx extension: gallery cards under each function and class of the API page.

sphinx-gallery finds the examples of a name only where the code calls it on a
module. Most examples call a verb as a method (``t.loc[...].shade()``), so this
extension searches the example files for the name and gives the paths to
sphinx-gallery's ``minigallery`` directive.
"""

import re
from pathlib import Path

EXAMPLES = Path(__file__).parent.parent / "examples"
#: The most cards under one name.
MOST = 4


def find_examples(name: str) -> list[str]:
    """Return the examples that use a public name, the best match first.

    An example that names it in its text (in double backticks) comes before one
    that only uses it.
    """
    found = []
    for path in sorted(EXAMPLES.glob("*/plot_*.py")):
        source = path.read_text()
        # a call, or a class or preset of the package
        if re.search(rf"\.{name}\(|\bmtk\.{name}\b", source):
            told = len(re.findall(rf"``(?:\w+\.)*{name}\b", source))
            found.append((-told, path.relative_to(EXAMPLES.parent).as_posix()))
    return [f"../{path}" for _, path in sorted(found)[:MOST]]


def add_cards(app, what, name, obj, options, lines) -> None:
    """Add the cards to the end of a docstring."""
    if what not in ("function", "class"):
        return
    paths = find_examples(name.rpartition(".")[2])
    if paths:
        lines += ["", ".. rubric:: In the gallery", ""]
        lines += [f".. minigallery:: {' '.join(paths)}", ""]


def setup(app) -> dict[str, bool]:
    """Connect to autodoc, after numpydoc has written the sections (500)."""
    app.connect("autodoc-process-docstring", add_cards, priority=900)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
