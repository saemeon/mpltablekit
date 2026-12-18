Showcases
---------

Finished pieces that show what the selection engine and a few lines of matplotlib can draw: a hand-drawn review, a marker pen, a receipt, ribbon headers, calendars and matrices. Most of them define a small verb of their own, a function ``verb(selection, **props)`` that draws through the base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``ImageLayer``, ``Layer``, ``LayerGroup``) and returns the selection. Such a verb works on every selection, chains with the built-in verbs and shows up in ``t.layers`` under its own label.
