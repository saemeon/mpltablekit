"""Verb modules use only public names of other package modules.

A user's verb has only the public interface; a built-in verb that needs a
private name of another module shows a gap in it (devdocs/architecture.md,
"Verb pattern"). Names private to the verb's own module are allowed.
"""

import ast
import inspect
from pathlib import Path

import pytest

import mpltablelayers

PACKAGE = Path(mpltablelayers.__file__).parent

# Modules whose public functions take a selection first.
VERB_MODULES = [
    "brackets",
    "cellaxes",
    "cellmarks",
    "footnotes",
    "highlight",
    "layers",
    "links",
]

# (module, name): private names a verb module may still use, with the reason.
EXCEPTIONS = {
    # The base layers register their artists with the table, so that `remove`
    # and `Table.artists` work; a user's verb goes through a base layer instead.
    ("layers", "_add_artists"),
    ("layers", "_remove_artists"),
    # A region outline needs the adjacency grid of the engine, which `blocks`
    # uses too; it is a detail of the built-in outline, not of a verb's toolkit.
    ("layers", "_grid"),
}

# Type aliases imported for annotations only, not part of the public interface.
TYPING_ONLY = {"Pad"}

PUBLIC = set(mpltablelayers.__all__)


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
    for name in mpltablelayers.__all__:
        obj = getattr(mpltablelayers, name)
        if not inspect.isfunction(obj):
            continue
        params = list(inspect.signature(obj).parameters)
        if params and params[0] == "selection":
            module = obj.__module__.rsplit(".", 1)[-1]
            assert module in VERB_MODULES, name
