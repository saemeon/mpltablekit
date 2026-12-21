Your own verbs and layers
-------------------------

A verb is a function that takes a selection, draws on it and returns it. The base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``ImageLayer``, ``AxesLayer``, ``LinkLayer``) place matplotlib artists on the cells and keep them there; the built-in verbs use the same ones. ``map_cells`` calls a layer once per cell. To run a function on each cell, column or row without a layer of your own, use ``map`` and ``apply``: see :doc:`/under_the_hood`.
