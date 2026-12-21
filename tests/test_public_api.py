"""Smoke test of the public interface: every name in `__all__` imports."""

import importlib
import inspect
import sys

import pandas as pd
import pytest

import mpltablekit


def test_all_has_no_duplicates():
    seen = set()
    duplicates = {n for n in mpltablekit.__all__ if n in seen or seen.add(n)}
    assert not duplicates


@pytest.mark.parametrize("name", mpltablekit.__all__)
def test_name_resolves(name):
    module = importlib.import_module("mpltablekit")
    assert getattr(module, name, None) is not None


def test_star_import_gives_all():
    namespace = {}
    exec("from mpltablekit import *", namespace)
    missing = set(mpltablekit.__all__) - set(namespace)
    assert not missing


def test_table_is_the_function():
    # The function `table` shadows the internal module of the same name.
    assert callable(mpltablekit.table)
    assert not isinstance(mpltablekit.table, type(mpltablekit))


# A public function whose first parameter is a selection or a table has a method
# of the same name on `Selection` or `Table` (devdocs/architecture.md).
METHOD_OWNERS = {
    "selection": "Selection",
    "sel": "Selection",
    "table": "Table",
    "t": "Table",
}
# selection_transform(sel) is the property `Selection.transform`.
NO_METHOD = {"selection_transform"}


def _functions_with_owner():
    for name in mpltablekit.__all__:
        obj = getattr(mpltablekit, name)
        if not inspect.isfunction(obj) or name in NO_METHOD:
            continue
        params = list(inspect.signature(obj).parameters)
        if params and params[0] in METHOD_OWNERS:
            yield name, METHOD_OWNERS[params[0]]


@pytest.mark.parametrize(("name", "owner"), list(_functions_with_owner()))
def test_function_has_a_method(name, owner):
    assert callable(getattr(getattr(mpltablekit, owner), name, None))


@pytest.mark.parametrize(("name", "owner"), list(_functions_with_owner()))
def test_method_has_the_signature_of_its_function(name, owner):
    # after a change, run tools/write_methods.py
    function = inspect.signature(getattr(mpltablekit, name))
    method = inspect.signature(getattr(getattr(mpltablekit, owner), name))
    assert (
        list(method.parameters.values())[1:] == (list(function.parameters.values())[1:])
    )
    assert method.return_annotation == function.return_annotation


@pytest.mark.parametrize(("name", "owner"), list(_functions_with_owner()))
def test_method_passes_every_argument_on(name, owner, monkeypatch):
    function = getattr(mpltablekit, name)
    signature = inspect.signature(function)
    seen = {}

    def record(*args, **kwargs):
        seen.update(signature.bind(*args, **kwargs).arguments)
        return "result"

    monkeypatch.setattr(sys.modules[function.__module__], name, record)
    kinds = {p.name: p.kind for p in list(signature.parameters.values())[1:]}
    given = {
        key: f"<{key}>"
        for key, kind in kinds.items()
        if kind is not inspect.Parameter.VAR_KEYWORD
    }
    extra = {} if len(given) == len(kinds) else {"zz_extra": 1}
    instance = object()
    result = getattr(getattr(mpltablekit, owner), name)(instance, **given, **extra)
    assert result == (None if signature.return_annotation == "None" else "result")
    first = next(iter(signature.parameters))
    assert seen.pop(first) is instance
    if extra:
        assert seen.pop(next(k for k in kinds if k not in given)) == extra
    assert seen == given


def test_plot_is_short_for_plot_column():
    short = inspect.signature(mpltablekit.Table.plot)
    assert short == inspect.signature(mpltablekit.Table.plot_column)


def test_a_verb_of_the_user_becomes_a_method(monkeypatch):
    def stamp(selection, word="ok"):
        """Write a word on the selection."""
        return selection.positions, word

    monkeypatch.setattr(mpltablekit.Selection, "stamp", stamp, raising=False)
    spec = mpltablekit.TableSpec.from_frame(pd.DataFrame({"a": [1]}))
    selection = mpltablekit.Selection(spec, ((1, 1),))
    assert selection.stamp("done") == (((1, 1),), "done")
