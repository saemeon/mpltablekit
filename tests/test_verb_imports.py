"""Verb modules use only public names of other package modules.

A user's verb has only the public interface; a built-in verb that needs a
private name of another module shows a gap in it (devdocs/architecture.md,
"Verb pattern"). Names private to the verb's own module are allowed.
"""

import ast
import inspect
from pathlib import Path

import pytest

import mpltablekit

PACKAGE = Path(mpltablekit.__file__).parent

# Modules whose public functions take a selection first.
VERB_MODULES = [
    "brackets",
    "cellaxes",
    "cellmarks",
    "cellsymbols",
    "footnotes",
    "highlight",
    "layers",
    "links",
    "structure",
    "textstyle",
]

# (module, name): private names a verb module may still use, with the reason.
EXCEPTIONS = {
    # A region outline needs the adjacency grid of the engine, which `blocks`
    # uses too; it is a detail of the built-in outline, not of a verb's toolkit.
    ("layers", "_grid"),
    # The footnote list is a part of the table's frame, with its own place in
    # the frame's stack of texts.
    ("footnotes", "_add"),
    ("layers", "_add"),
    # A mark stands after the text seen in its cell, which can be a label over
    # several cells, at the end of its last line.
    ("footnotes", "_shown_text"),
    ("footnotes", "_last_line"),
    # A layer in the table layout registers with the table and measures by the
    # cell padding and row heights of its size record: core of `Layer`, not of
    # a verb's toolkit (devdocs/design-content-layers.md).
    ("layers", "_set_content"),
    ("layers", "_content_width"),
    ("layers", "_content_row_height"),
    ("layers", "_content_text_height"),
    ("layers", "_content_text"),
    ("layers", "_content_pad"),
    # `span` takes the look of the text it covers; a label over several cells is
    # one artist of the table, which no public name gives.
    ("layers", "_shown_text"),
    ("layers", "_shown_content"),
    ("cellmarks", "_shown_content"),
    # `span` keeps the pad set on the cell it takes its look from.
    ("layers", "_mtk_pad_em"),
    # A text under a span is not drawn; the cell draws its own text, so the cells
    # must know the span.
    ("layers", "_cover"),
    # Decimal alignment measures texts in the table layout, before the widths.
    ("textstyle", "_align_decimals"),
    # A layer tells its table that it styles it, and checks that its selection
    # is of the grid as drawn now: core of `Layer` (devdocs/design-row-structure.md).
    ("layers", "_use"),
    # Marks at the cell edge in the layout (`align="edge"`) widen their box to
    # the padded cell at each draw: placement inside `CellContent`, which has
    # no public option for a box that fills its cell.
    ("cellmarks", "_follow_font"),
    ("cellmarks", "_cell_text"),
    ("cellmarks", "_content_pad"),
    # The row verbs change the row layout the table was drawn from and draw its
    # grid again: the table does both, a verb's toolkit cannot.
    ("structure", "_indent"),
    ("structure", "_insert_row"),
}

# Type aliases imported for annotations only, not part of the public interface.
TYPING_ONLY = {"Pad"}

PUBLIC = set(mpltablekit.__all__)


def _own_private_names(tree: ast.Module) -> set[str]:
    """Return the private names the module defines itself."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
            names.add(node.attr)
    return {n for n in names if n.startswith("_")}


def _violations(module: str) -> list[str]:
    source = (PACKAGE / f"{module}.py").read_text()
    tree = ast.parse(source)
    own = _own_private_names(tree)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level > 0:
            path = node.module or ""
            for alias in node.names:
                if not path:
                    # `from . import x`: a module of the package
                    if alias.name.startswith("_"):
                        found.append(f"private module {alias.name}")
                elif alias.name not in PUBLIC and alias.name not in TYPING_ONLY:
                    found.append(f"{alias.name} from .{path}")
        elif isinstance(node, ast.Attribute):
            name = node.attr
            private = name.startswith("_") and not name.startswith("__")
            if private and name not in own and (module, name) not in EXCEPTIONS:
                found.append(f"attribute {name} (line {node.lineno})")
    return found


@pytest.mark.parametrize("module", VERB_MODULES)
def test_verb_module_uses_public_names_only(module):
    assert _violations(module) == []


def test_every_verb_module_is_checked():
    # a public function with a selection first lives in a checked module
    for name in mpltablekit.__all__:
        obj = getattr(mpltablekit, name)
        if not inspect.isfunction(obj):
            continue
        params = list(inspect.signature(obj).parameters)
        if params and params[0] == "selection":
            module = obj.__module__.rsplit(".", 1)[-1]
            assert module in VERB_MODULES, name
