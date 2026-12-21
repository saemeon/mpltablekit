"""The code blocks of README.md run in one namespace; the API page names true values."""

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytest

import mpltablekit as mtk

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


@pytest.mark.skipif(
    not hasattr(pd, "col"), reason="the quick start uses pd.col, which needs pandas 3"
)
def test_readme_code_runs():
    blocks = re.findall(r"```python\n(.*?)```", README.read_text(), re.S)
    assert len(blocks) == 3
    namespace: dict = {"__name__": "__main__"}
    try:
        for block in blocks:
            exec(block.replace("plt.show()", ""), namespace)
    finally:
        plt.close("all")


def test_api_page_gives_the_values_of_the_presets():
    page = (ROOT / "docs" / "api.md").read_text()
    rows = re.findall(r"^\| `(\w+)` \| `((?:Header|Row)Style\(.*\))` \|", page, re.M)
    names = {"plain_header", "booktabs", "boxed", "grouped"}
    names |= {"indented_rows", "title_rows", "label_columns"}
    assert {name for name, _ in rows} == names
    for name, code in rows:
        assert eval(code, vars(mtk)) == getattr(mtk, name)
