Creative layers
---------------

Playful examples of what the selection engine and a few lines of matplotlib can draw: hand-drawn marks, a marker pen, a sticky note, ribbon headers, a receipt and a calendar. Most of them define a small verb of their own, a function ``verb(selection, **props)`` that draws through the base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``ImageLayer``, ``Layer``, ``LayerGroup``) and returns the selection. Such a verb works on every selection, chains with the built-in verbs and shows up in ``t.layers`` under its own label.
