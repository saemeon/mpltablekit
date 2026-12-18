# Base-layer level: design proposal (2026-12-18)

Status: proposal. Nothing is built. This proposal assumes the verb toolkit work in worktree `happy-merkle-50b2a8` (`Selection.split`, `refuse_per`, `Selection.get_*`, the public bands, and `Layer` placing new artists).

Owner rules that the design serves:
- A plain verb returns the selection, so verbs chain: `t.loc[...].shade().outline()`.
- An `add_*` verb returns what it adds.
- Layers stay reachable through the table.

## 1. Current state (verified 2026-12-18)
- Atoms: `PatchLayer`, `PathLayer`, `TextLayer`, `AxesLayer`, `LinkLayer`. A plain `Layer(selection, artists)` can now also place new artists.
- Collection: `LayerGroup(selection, layers)`.
  - It copies the artists of its children once, when it is made.
  - **Double registration: no.** `Table._add_artists` skips artists it already holds (by `id`). Check: a `shade(per="cell")` on 4 cells registered 4 artists, all unique.
  - **Stale state: yes.** `g.layers[0].remove()` leaves `g.artists` at 4 artists. Only 3 of them are still live in `t.artists`. A child does not know its parent.
  - It has no `len`, no iteration, no indexing and no add.
- Roles are ad hoc: `_DataBars.bars` and `.zero_lines` (a private subclass), and `heat` sets `group.mappable`.
- Refit is ad hoc. Five places register a closure with `table.backend.on_layout(...)`: `_round_box`, `_region_outline`, `_restack` (notes and footnotes), `links._track_axes`, and the table's own anchors. The layer does not own its closure, so after `remove()` the closure still runs on a dead artist.
- There is no registry of layers. `Table.artists` is a flat list of artists, with styles and layers mixed.
- Return values: every verb and method returns a `Layer` or `LayerGroup`; `add_axes` returns an `AxesLayer`. 15 example files and 7 test files keep a returned layer. One example reads `heat.mappable`, for a colorbar.

## 2. Atom contract (the `Layer` base)
A layer is **a selection plus the artists drawn on it**.

| Part | Contract | Change |
|---|---|---|
| Coordinates | Artists live on `selection.transform` (or `selection_transform(sel, pad)`). Display-coordinate artists refit (next row). | none |
| Placement | `Layer(selection, artists)` adds unplaced artists to the table's axes, unclipped. | done in toolkit work |
| Refit | **New:** the method `Layer.update_positions()`. It does nothing by default. The table calls it on each registered layer after each layout. It replaces the `backend.on_layout` closures. The name follows matplotlib's `Table._update_positions`, which is the same step. | B |
| Z-order | A layer without `zorder` takes its band from its kind: filled patch 1, line 2, unfilled patch `OUTLINE_ZORDER`, text `TEXT_ZORDER`. New: the class attribute `Layer.zorder_band` documents the band, plus `Layer.set_zorder(z)` (sets every artist). | A |
| Label | **New:** `Layer.label`, a str, with matplotlib's `set_label` and `get_label`. A verb labels its layer with its own name (`"shade"`, `"data_bars"`). The parts of a composite layer get role labels (`"bars"`, `"zero_lines"`). Labels replace the ad hoc attributes. | A |
| Properties | `Layer.set(**props)` is `Artist.set` on each artist. A layer has no verb methods, so `Layer.set` and `Selection.set` never meet. | none |
| Remove | `remove()` removes the artists, unregisters the layer from the table registry and from its parent group, and drops its refit. | A |

## 3. Collection contract (`LayerGroup`)
`LayerGroup` is a `Layer` and a sequence of layers, so it nests.

- **Live artists.** `group.artists` is a property: the artists of the children, computed on each access, so it cannot go stale. A child keeps `parent`.
- **Sequence.** `len(g)`, `iter(g)`, `g[i]`, `g[i:j]` (a new group on the same layers), as for a list.
- **Roles by label.** `g["bars"]` gives a `LayerGroup` of the children (recursively) whose label is `"bars"`, as `DataFrame.__getitem__` selects by label. `g.labels` lists the labels in use. This replaces `_DataBars` (the class goes away).
- **Combining.**
  - `g.add(layer)` appends a layer. The name follows `set.add` and the project's `add_*` vocabulary.
  - `LayerGroup(selection, [a, b])` combines layers.
  - `a + b` is an option: it reads well, but `+` on layers can be read as "stack". Recommendation: no operator in the first step.
- **Combined values.** `mappable` stays an attribute of the group, as matplotlib's `ContourSet` is a mappable. `heat` sets it on its group as now.
- **`set` and `remove`** go to every child.

## 4. Table registry
- **New:** `Table.layers` is the root `LayerGroup` of the table. Every layer registers there when it is made, in the order added, and leaves it on `remove()`.
  - `t.layers[-1]` gives the last layer.
  - `t.layers["shade"]` gives all `shade` layers.
  - `t.layers["heat"][-1].mappable` gives the colour scale.
- **Option:** `Selection.layers` gives the layers whose selection overlaps the selection, e.g. `t.loc["x"].layers.remove()`. It is cheap once the registry exists.
- `Table.artists` stays: it is the artists of `t.layers`, plus the artists of the styles (rules, span texts), in drawing order. The private `_add_artists` and `_remove_artists` go away, and the registry replaces them. This removes two of the three exceptions in `tests/test_verb_imports.py`.
- The table's layout hook calls `layer.update_positions()` for each layer in `t.layers` that overrides it.

## 5. Built-in verbs under the owner's rule

| Verb or method | Returns now | Returns after | Label(s) in `t.layers` |
|---|---|---|---|
| `shade`, `outline`, `rule`, `span`, `heat` | Layer / LayerGroup | `Selection` | verb name; `span` parts `"box"` and `"text"` |
| `data_bars`, `icons`, `delta_arrows` | LayerGroup (`_DataBars`) | `Selection` | `data_bars` parts `"bars"` and `"zero_lines"` |
| `highlight_max`, `_min`, `_between`, `_null` | LayerGroup | `Selection` | verb name |
| `annotate` | LinkLayer / group | `Selection` (see the note below) | `"annotate"` |
| `map_cells` | LayerGroup | `Selection` | label of the layer callable, or `"map_cells"` |
| `add_bracket`, `add_badge`, `add_footnote` | LayerGroup / TextLayer / Layer | the `Layer` it adds (unchanged) | verb name; bracket parts `"line"` and `"text"` |
| `add_connection` | LinkLayer | `LinkLayer` (unchanged) | |
| `add_color_key` | LayerGroup | `LayerGroup` (unchanged) | |
| `add_axes`, `add_row_axes`, `add_column_axes` | AxesLayer / Axes | `Axes` (`add_axes` changes from `AxesLayer`) | the `AxesLayer` stays in `t.layers` |
| `add_note` (Table) | TextLayer | `TextLayer` (unchanged) | |
| `Selection.set` | Selection | Selection | |

Notes:
- **`annotate`.** matplotlib's `annotate` returns the `Annotation`. Under the rule, it is a plain verb and returns the selection. This is a break from matplotlib. An option is to rename it `add_annotation` (it returns a `LinkLayer`). Decision for the owner.
- **Colorbar of `heat`.** `fig.colorbar(t.layers["heat"][-1].mappable)` is longer than today. An option is a `Table.get_mappable()` that gives the last mappable. Recommendation: the label lookup only, and change the one example.
- **The method forms in `grid.py`.** These become `verb(self, ...); return self` for plain verbs. The functions (`mtl.shade(sel)`) return the selection too (function = method rule).

## 6. Options with effort

| Option | Content | Effort | Impact |
|---|---|---|---|
| **A. Live collection and registry** | Sections 2 and 3 without refit; `Table.layers`; labels; `_DataBars` removed. | about 1 day | Additive except that `group.artists` becomes a property and `_DataBars` goes (it is private). No return-type change. |
| **B. A + refit contract** | `Layer.update_positions()`; the five `on_layout` closures move into layers (`_RoundBox`, `_RegionOutline`, track axes, the note stack). | +1 day | Fixes refits that run after `remove()`. Gives user verbs a public refit, which fills the `backend.on_layout` gap from the toolkit report. Pixel check of the gallery against HEAD. |
| **C. B + return types** | The owner's rule over all verbs (section 5), the method forms, the docstrings, 15 examples, 7 test files, README, CHANGELOG (a hard cut at stage alpha). | +1 to 1.5 days | The breaking change. It needs A first, or the layers become unreachable. |

**Recommendation:** do A and B as one roadmap item (no break), then C as a second item in the same release. C depends on A (the registry), and B makes the registry useful at once. Open owner questions: `annotate` vs `add_annotation`; whether `Selection.layers` is in scope; whether there is a `+` on layers (recommended: none).
