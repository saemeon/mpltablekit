"""Sphinx configuration for the mpltablekit documentation."""

import logging
import sys
from importlib.metadata import version as _version
from pathlib import Path

# _scraper.py and _minigallery.py sit next to this file
sys.path.insert(0, str(Path(__file__).parent))

project = "mpltablekit"
author = "Simon Niederberger"
copyright = "2026, Simon Niederberger"
release = _version("mpltablekit")
version = ".".join(release.split(".")[:2])

extensions = [
    "myst_parser",
    "numpydoc",
    "sphinx.ext.autodoc",
    "sphinx_gallery.gen_gallery",
    "sphinx_llm.txt",
    "_minigallery",
]

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

# API pages: numpydoc renders the docstrings; members are listed by hand in api.md
autodoc_typehints = "none"
numpydoc_show_class_members = False
numpydoc_xref_param_type = False

sphinx_gallery_conf = {
    "examples_dirs": "../examples",
    "gallery_dirs": "auto_examples",
    "filename_pattern": r"/plot_",
    # run_all.py renders every example to PNG; it is not an example
    "ignore_pattern": r"run_all\.py|__init__\.py",
    # the sections follow the model (table, cells, verbs), then headers and rows,
    # charts, own verbs, whole pieces and other back ends
    "subsection_order": [
        "../examples/tables",
        "../examples/selections",
        "../examples/cells",
        "../examples/layout",
        "../examples/charts",
        "../examples/own",
        "../examples/design",
        "../examples/creative",
        "../examples/integrations",
    ],
    "within_subsection_order": "FileNameSortKey",
    # the minigallery directive (_minigallery.py) warns without it
    "backreferences_dir": "auto_examples/backreferences",
    # figures saved with a tight box, so the cards show little empty space
    "image_scrapers": ("_scraper.tight_scraper",),
    "download_all_examples": False,
    # a call's return value as the last line of a cell is not printed
    "capture_repr": (),
}

html_theme = "pydata_sphinx_theme"
html_title = "mpltablekit"
html_theme_options = {
    "github_url": "https://github.com/saemeon/mpltablekit",
    "navbar_align": "left",
    "show_toc_level": 2,
}
html_static_path = ["_static"]

# llms.txt (llmstxt.org): an index and a Markdown copy of each page for agents;
# llms-full.txt holds all pages in one file
llms_txt_full_build = True
llms_txt_exclude = ["sg_execution_times", "**/sg_execution_times", "genindex", "search"]
llms_txt_description = "Tables for matplotlib, styled the way you select in pandas"
llms_txt_details = (
    "Install with `pip install mpltablekit` and import it as "
    "`import mpltablekit as mtk`. `mtk.table(df, ax=ax)` draws a pandas "
    "DataFrame and returns a `Table`. `t.loc`, `t.iloc`, `t.cells`, `t.rows`, "
    "`t.header` and `t.labels` select cells as a `Selection`, with pandas keys: "
    "labels, positions, masks, functions of `t.data` and `pd.col` expressions. "
    "`sel.where(cond)` keeps the cells that meet a condition, and `sel.set(...)` "
    "sets their look. A plain verb returns the selection, so calls chain; an "
    "`add_*` verb returns what it adds; `sel.map` and `sel.apply` run your own "
    "function on each cell, column or row. "
    "For a long text, `set` takes `rotation=90`, `wrap=True` (breaks at the "
    "column width) and `max_lines=1` (cuts with an ellipsis). `mtk.Theme` holds "
    "a look for `table(theme=...)`. "
    "Every element on the table is a plain matplotlib artist on "
    "`Selection.transform`; `shade`, `outline` and `rule` take `per=` (block, "
    "cell, box). Every public function whose first argument is a selection or a "
    "table is also a method of the same name: `mtk.shade(sel)` is `sel.shade()`. "
    "`sel.indent()`, `sel.insert_title_row(text)` and `sel.insert_empty_row()` "
    "give a plain row index its structure; insert rows before you style the "
    "table. The API page lists "
    "every public name; the gallery shows each feature as runnable code."
)


class _MarkdownNodeFilter(logging.Filter):
    """Drop "unknown node type" warnings of the Markdown copy for llms.txt.

    sphinx-llm builds the Markdown pages with sphinx-markdown-builder, which skips
    nodes it cannot write (gallery images, abbreviations, numpydoc classifiers)
    with a warning. The HTML build is unaffected, so the strict build drops only
    these.
    """

    def filter(self, record):
        return "unknown node type" not in record.getMessage()


def setup(app):
    logging.getLogger("sphinx.sphinx.util.docutils").addFilter(_MarkdownNodeFilter())
