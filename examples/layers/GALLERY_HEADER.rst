Layers on a table
-----------------

A layer puts one plain matplotlib artist on the cells of a selection, with the selection's ``transform``, so it follows the cells. Six base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``ImageLayer``, ``AxesLayer``, ``LinkLayer``) and ``map_cells`` build every configuration in this section: shade, span, outlines, rules, heat colouring, data bars, icons and images, brackets and badges, footnotes, notes and annotations. Without a ``zorder``, a patch, line or image sits above the cell fills and below the cell texts. The same layers work on blume and plottable tables: see "Other table back ends".
