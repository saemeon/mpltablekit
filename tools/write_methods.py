"""Write the signatures of the verb methods from the verb functions.

Each public function whose first parameter is a selection or a table is also a
method of `Selection` (``grid.py``) or `Table` (``_table.py``) of the same name,
which calls the function. This script rewrites these methods with the parameters of
their functions, so that editors and ``help`` show them. Run it after a change of a
signature, from the repo root, in the project environment:

    uv run python tools/write_methods.py

A new method needs a stub first: its ``def`` with a one-line docstring, the import
of the module and the call. `tests/test_public_api.py` compares the signatures.
"""

import ast
import importlib
import inspect
import subprocess
from pathlib import Path

PACKAGE = Path(__file__).parent.parent / "src" / "mpltablekit"
FILES = {"grid.py": "Selection", "_table.py": "Table"}
#: Methods that call another method of the table: name -> that method.
SHORT = {"plot": "plot_column"}


def _target(method: ast.FunctionDef) -> tuple[str, str] | None:
    """Return the module and function a method calls, or None if it is no delegate."""
    last = method.body[-1]
    call = getattr(last, "value", None)
    if not isinstance(call, ast.Call) or not call.args:
        return None
    first = call.args[0]
    if not (isinstance(first, ast.Name) and first.id == "self"):
        return None
    if not isinstance(call.func, ast.Attribute) or call.func.attr != method.name:
        return None
    if not isinstance(call.func.value, ast.Name):
        return None
    return call.func.value.id, method.name


def _annotation(value: object) -> str:
    return value if isinstance(value, str) else getattr(value, "__name__", str(value))


def _signature(func: object) -> tuple[str, str, str]:
    """Return the parameters, the arguments of the call and the return annotation."""
    signature = inspect.signature(func)
    params, args, star = ["self"], [], False
    for param in list(signature.parameters.values())[1:]:
        text = param.name
        kind = param.kind
        if kind is param.KEYWORD_ONLY and not star:
            params.append("*")
            star = True
        if kind is param.VAR_KEYWORD:
            text, arg = f"**{param.name}", f"**{param.name}"
        elif kind is param.KEYWORD_ONLY:
            arg = f"{param.name}={param.name}"
        else:
            arg = param.name
        text += f": {_annotation(param.annotation)}"
        if param.default is not param.empty:
            text += f" = {param.default!r}"
        params.append(text)
        args.append(arg)
    returns = _annotation(signature.return_annotation)
    return ", ".join(params), ", ".join(args), returns


def _method(name: str, module: str | None, doc: str) -> str:
    """Return the source of a method that calls ``module.name``."""
    if module is None:
        func = getattr(importlib.import_module("mpltablekit"), SHORT[name])
        call = f"self.{SHORT[name]}("
        imported = ""
    else:
        func = getattr(importlib.import_module(f"mpltablekit.{module}"), name)
        call = f"{module}.{name}(self, "
        imported = f"        from . import {module}\n\n"
    params, args, returns = _signature(func)
    result = "" if returns == "None" else "return "
    lines = f'    def {name}({params}) -> {returns}:\n        """{doc}"""\n'
    return f"{lines}{imported}        {result}{call}{args})\n"


def rewrite(path: Path, owner: str) -> int:
    """Rewrite the delegates of a class; return how many there are."""
    source = path.read_text()
    lines = source.splitlines(keepends=True)
    classes = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef)]
    (cls,) = [node for node in classes if node.name == owner]
    count = 0
    for method in reversed([n for n in cls.body if isinstance(n, ast.FunctionDef)]):
        target = _target(method)
        if target is None and method.name not in SHORT:
            continue
        module = None if target is None else target[0]
        doc = ast.get_docstring(method) or ""
        text = _method(method.name, module, doc)
        lines[method.lineno - 1 : method.end_lineno] = [text]
        count += 1
    path.write_text("".join(lines))
    return count


if __name__ == "__main__":
    for file, owner in FILES.items():
        print(f"{file}: {rewrite(PACKAGE / file, owner)} methods")
    paths = [str(PACKAGE / file) for file in FILES]
    subprocess.run(["ruff", "format", "-q", *paths], check=True)
