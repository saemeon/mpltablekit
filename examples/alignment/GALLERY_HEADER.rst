Alignment
---------

``align_columns`` places each data column of a table between two edges, and ``align_rows`` centres each data row on a value, in any coordinate system: the data of an axes, the columns or rows of another table, or the figure. ``align_below`` places a table under the x axis of an axes, each data column between two column edges in data units, dates included. ``align_beside`` places a table next to the y axis, each data row centred on its row centre, e.g. the position of its bar. Row heights stay fixed in inches. Both place the table again each time matplotlib lays it out, so the table follows figure resizing and new axis limits.
