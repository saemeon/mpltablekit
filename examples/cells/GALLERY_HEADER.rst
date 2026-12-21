Say what happens to the cells
-----------------------------

A verb acts on the selected cells and returns the selection, so calls chain. ``set``, ``bold``, ``italic`` and ``color`` change the cells. ``heat``, ``data_bars``, ``icons``, ``images`` and the ``highlight_*`` verbs draw by the value of each cell. ``shade``, ``outline``, ``rule`` and ``span`` draw a shape. An ``add_*`` verb, such as ``add_footnote`` or ``add_badge``, adds an object and returns it. All of them follow the cells when the table or the figure changes size.
