Headers and row labels
----------------------

A ``HeaderStyle`` says how a multi-level header is drawn, and a ``RowStyle`` how the row labels are drawn; pass a preset or your own as ``header=`` and ``rows=``. ``HeaderLayout.from_columns`` computes header levels from flat columns of periods, timestamps, intervals or split texts. Title rows, indents and empty rows come from a row MultiIndex, or on a plain index from ``insert_title_row``, ``indent`` and ``insert_empty_row``.
