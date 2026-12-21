Other back ends and the pandas Styler
-------------------------------------

The same selections and layers on tables from `blume <https://github.com/swfiua/blume>`_ and
`plottable <https://github.com/znstrider/plottable>`_, and tables from an existing pandas ``Styler``. ``mtk.table(..., backend="blume")`` draws through blume, ``mtk.Table.wrap`` wraps a table that plottable drew, and ``mtk.table(styler)`` draws a Styler; the page :doc:`/styler` lists what it reads. blume and plottable are no dependencies of mpltablekit: install them yourself to run these examples.
