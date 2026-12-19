# Design note: content layers

Status: B1 built (2026-12-18): section 2, with `TextLayer`, `ImageLayer` and `images` taking `in_layout=`; the image request is width at the set row height (the `fit="height"` case, no `fit` parameter). B2 built (2026-12-19): `CellContent(selection, box)` on `offsetbox`, in the layout by default; its texts and packer spacing follow the cell font size (sizes read at `rcParams["font.size"]`), and the cells count its width under the auto font size (matplotlib and blume); `icons` and `delta_arrows` take `in_layout=`; measured draw 0.64 s vs 0.35 s plain for 1000 two-line cells, with the box extent cached. C not built. Roadmap item "Set draws through layers" (topic "Core design questions").

Question: option (b), "content layers". A layer in a cell reports the size it needs, and the table layout (row heights, column widths, label-column fitting, `align_*`) makes room for it. Plain cell text stays the default content. Also: how (b) leads to (c), "everything as layers, the drawn table only a grid", and where style sheets sit.

Sources, read on 2026-12-18: `_sizes.py`, `_backend.py`, `_table.py`, `_hooks.py`, `layers.py`, `align.py`, `_cellprops.py`, `_styled.py`, `cellmarks.py`; matplotlib 3.10.8 `table.py` (`Table.draw`, `_update_positions`, `_auto_set_font_size`, `Cell.auto_set_font_size`) and `offsetbox.py`; `devdocs/design-sizes-at-draw.md`, `devdocs/design-base-layers.md`. Measurement scripts: scratchpad `bench.py`, `bench_layout.py`, `bench_offsetbox.py` (not committed).

## 1. How layout works today (verified)

### matplotlib and blume
One record per table, `Sizes` (`Table._sizes`, `_sizes.py`), holds the sizes in em. An em is the base font size: `fontsize` given to `table`, else 10 pt. The record does not follow the auto font size.

The layout runs in `_HookedTable._update_positions` (blume: `_BlumeTable._update_positions`), in this order:

| Step | Who | What is measured | Unit |
|---|---|---|---|
| 1. `_sizes.layout` | us | Label columns: the widest cell text (`Text.get_window_extent`) plus indent plus pad. Data columns with a fixed font size: at least their widest text. Rows: base 1.2 em times the set factor; a text with `\n` adds its extra height (`extra_height`: full extent minus the first line). Span texts of one row count for that row (`Sizes.span_texts`). | pixels from the renderer (`points_to_pixels`), then written to the cells as axes fractions (`cell.set_width(px / ax.bbox.width)`) |
| 2. `Table._update_positions` | matplotlib | `_autoColumns`; auto font size (`Cell.auto_set_font_size` shrinks each cell until its text fits the width, then all cells take the smallest size; blume also checks the height and can grow the font in a `bbox`); `_do_cell_alignment`; `bbox` scale or `loc` placement | axes fractions |
| 3. `_hooks.run_hooks` | us | anchors of selections, `Layer.update_positions` of each layer, `SpanText.update`, the `align_*` hook (which reads `rows_px`, `cols_px` and places the cells again) | display |
| 4. `_sizes.record` | us | cell extents after all placement | `rows_pt`, `cols_pt` in points, `box` in figure fractions |

When it runs: an invisible `_LayoutTrigger` at zorder -inf runs it first in the axes draw, so layers never draw with the cells of the last frame. matplotlib's `Table.draw` then runs `_update_positions` again. **So the layout runs twice per draw** (counted: 2 calls of `_sizes.layout` per `fig.canvas.draw()`). It also runs on `get_window_extent` and in tight layout.

What layers contribute today: nothing. A layer only reads the cells (through `selection.transform`) after step 2. Only cell texts and one-row span texts feed the sizes.

### plottable
No `Sizes`. plottable places its cells once, in data coordinates (column widths relative, each row 1 high, axes limits set once). `_PlottableLayout` runs the layout callbacks at each draw, but nothing moves. `set(height=, width=, pad=, va=, visible_edges=)` raise `NotImplementedError`.

## 2. Content-layer contract (option b)

A content layer is an ordinary `Layer` that also reports a size. Three additions to `Layer`, in matplotlib's vocabulary:

| Member | Meaning | matplotlib model |
|---|---|---|
| `set_in_layout(bool)`, `get_in_layout()` | If True, the layer's size counts for the cells' box. Default False for every layer today (shade, outline, bars stay decoration). | `Artist.set_in_layout` (tight and constrained layout) |
| `get_required_width(renderer)` | Width the layer needs, in display units (pixels), pad included. | `Cell.get_required_width`, which the layout already calls (`_mtl_required_width`) |
| `get_required_height(renderer, width)` | Height the layer needs, in display units, for a box of `width` pixels. | height-for-width, as Qt's `heightForWidth`; matplotlib has no name for it |

Rules:
1. **Units.** Display units, as `get_window_extent`. The layout already works in pixels, and the renderer gives the dpi. The record (`Sizes`) keeps em; requests are never stored in em.
2. **When.** `_sizes.layout` asks each content layer on a matplotlib or blume table, in step 1, before matplotlib positions the cells. Widths first (all columns), then heights with the final column width. So a layer may make its height depend on the width (an image with an aspect, a wrapped text), not the reverse.
3. **Pure.** A request depends only on the layer's own content, the dpi and the given width; never on the cell's current box (that would loop). A text measures with `get_window_extent`, which does not depend on the position. The layout runs twice per draw, so a layer may cache its request by (content, dpi, width).
4. **Placement after.** `update_positions` runs in step 3, as now. A content layer places its artists there or through `selection.transform`; it must not change its size there (the size would be one frame late).
5. **One cell or one track.** A request counts for heights if the layer's selection lies in one row, and for widths if it lies in one column, as one-row span texts today. A layer over several rows and columns (a span) does not size the grid.
6. **Several content layers in a cell** overlay: the cell takes the largest request. To stack contents, one layer holds them (section 3, "packers").
7. **Cell text.** A content layer on a cell hides the cell text by default (`Text.set_visible(False)`; the string stays for the Styler reader and exports). `remove()` shows it again and marks the table stale.
8. **Z-order.** Content sits in the table band, `CONTENT_ZORDER = TABLE_ZORDER + 0.01` (new public band), not at `TEXT_ZORDER` (3). Reason: a `span` (2.55) must cover content as it covers cell texts. Today a `TextLayer` at 3 draws over a span.

Where the layout reads it: `need(col)` in `_sizes.layout` takes the max of the cell's `_mtl_required_width` and the requests of the content layers in that cell; the height loop takes the max of `base + extra` and the requests. A lookup `Table._content: dict[(row, col), list[Layer]]` keeps this O(cells), as `Table._span_texts` does for span texts. Label-column fitting, the data-column minimum with a fixed font size, `bbox` and `align_*` then work unchanged, because they read the widths and heights that step 1 wrote.

## 3. Content layers to build

| Layer | Request | Notes |
|---|---|---|
| `TextLayer(..., in_layout=True)` | text extent plus the cell pad | the one-line case; follows the cell font size unless `fontsize` is given (as `SpanText`) |
| `ImageLayer` (roadmap item "Image layer") | `fit="width"`: width none, height = width / aspect. `fit="height"`: height = set row height (em factor only, so no loop), width = height × aspect | builds on the coordinator's `AxesImage` on `selection.transform` |
| `CellContent(selection, box)` | `box.get_bbox(renderer)` plus pad | wraps a `matplotlib.offsetbox` tree: `TextArea`, `OffsetImage`, `DrawingArea`, packed by `HPacker` / `VPacker`; placed with `AnnotationBbox(box, xy, xycoords=selection.transform, box_alignment=...)` |

The packers are matplotlib's own measured layout of mixed content, so we do not write a box model. Checked: a `VPacker` of a `TextArea` at 8 pt over one at 6.4 pt measures 31.8 × 20.4 px at 100 dpi (one 8 pt row is 13.3 px), and an `AnnotationBbox` placed on `t.cells[1, 1].transform` draws in the cell and follows it.

Verbs that would gain `in_layout=`: `icons` and `delta_arrows` (today a `TextLayer` at the cell edge, placed over the cell text with no room made), a future `two_line` or `sublabel` verb, `map_cells` with a content callable.

## 4. Use cases checked against the contract

1. **Two-line cell, value over a muted delta.** Today: `set(text="12.3\n+0.4")` grows the row (`extra_height`) but both lines share colour and size. With (b): `CellContent` of `VPacker([TextArea(value), TextArea(delta, color="0.5", size=0.8 em)], align="right")`. Height request 20.4 px; the row grows from 13.3 to 20.4 px plus pads; neighbours in the row grow too (rule 5). Width request counts for a label column and for a data column with a fixed font size. Works under the contract.
2. **Image cell with aspect.** `ImageLayer(sel, img, fit="width")`: widths first, then the row height is width / aspect. With a `bbox`, the rows scale after, so the aspect holds only without `bbox`, or with `aspect` kept by the image itself (`AxesImage` with `aspect="equal"` inside the cell box, letterboxed). Works; the `bbox` caveat goes in the docstring.
3. **Icon plus text.** `CellContent` of `HPacker([TextArea("●", color=c), TextArea(text)], sep=3)`. Width = icon + 3 pt + text; a label column fits it at each draw. Today `icons` places the glyph at the cell edge and may overlap a long text. Works.

## 5. What breaks or changes

| Part | Under (b) | Under (c) |
|---|---|---|
| **Styler reader** (`_styled.apply`) | No change: it writes cell texts and calls `Selection.set`. A content layer added later hides the styled text, which stays readable. | `apply` writes the text of the default text layers; exports read layers, not cells. |
| **`set(text=...)` and text keys** | A cell with a content layer: text keys go to the layer's text artists, as they go to a `SpanText` today (`_cellprops.apply` already routes by `Table._span_texts`). `set(text=)` there sets the hidden cell string; proposal: it raises `ValueError` that names the layer, since a silent change of a hidden text is a trap. Decision for the owner. | `set` targets the default text layer of each cell; one path. |
| **`span`** | Covers content once content is at `CONTENT_ZORDER` (rule 8). Its text comes from the top-left cell text; with a content layer there it should take the layer's text. Small change. | same |
| **Auto font size** | matplotlib shrinks only cell fonts, by the cell text width. Content layers that follow the cell font size (rule in section 3) shrink with it. For the shrink to see content, our `_BackFill.get_required_width` adds the content width scaled by (cell font / layer font); matplotlib's loop then shrinks until both fit. Without this, wide content overflows under the auto font size. | The auto font size moves to us (the loop is 10 lines); matplotlib's goes. |
| **Sizes record** (`Table._sizes`) | Unchanged fields; the drawn sizes include content. Optional new field `requests: dict[(row, col), (w, h)]` in points, for an export. | The record becomes the grid's only state. |
| **`align_below` / `align_beside`** | Free: they read `rows_px` and `cols_px`, which include content. | same |
| **blume** | Same path (`_BlumeTable._update_positions` calls `_sizes.layout`). blume's own auto font size can grow the font in a `bbox`; content that follows the cell font follows it too. | blume's cell drawing is no longer used; only its auto font size differs, so the back end loses its reason to exist except as a look. |
| **plottable** | No sizes: content layers draw, but `set_in_layout(True)` raises `NotImplementedError`, as `set(height=)` does. plottable has its own content model (`ColumnDefinition(plot_fn=, textprops=)`). | plottable stays a wrapped table: layers on its cells, no grid of ours. |
| **Exports** (roadmap "Table outputs") | Read cell texts and properties as now, plus content layers by label. | Read the grid plus layers: one model, but every export must understand layers. |
| **Layout cost** | Requests are measured twice per draw unless cached (rule 3). | Same, plus one text artist per cell always. |

## 6. Cost (measured)

50 × 20 frame, figure 16 × 14 in, `bbox=(0, 0, 1, 1)`, Agg, matplotlib 3.10.8, Python 3.14, median of 5 (SVG, PDF: 3) redraws after a first draw.

| Case | Build | Agg draw | SVG | PDF |
|---|---|---|---|---|
| plain, `fontsize=8` | 0.03 s | 0.36 s | 0.41 s, 829 kB | 0.44 s, 43 kB |
| + one `TextLayer` per body cell | 0.11 s | 0.46 s | 0.56 s, 1262 kB | 0.56 s, 50 kB |
| texts moved to `TextLayer`s, cell texts empty | 0.16 s | 0.33 s | 0.42 s, 828 kB | 0.40 s, 40 kB |
| + layer texts measured once more per layout (content requests, uncached) | 0.11 s | 0.50 s | 0.59 s, 1262 kB | 0.61 s, 50 kB |
| texts moved to `AnnotationBbox(VPacker)` of 2 lines | 0.15 s | 0.59 s | | |

Auto font size gives the same picture (plain 0.37 s, extra layer 0.48 s, moved 0.35 s).

Findings:
1. **One artist per cell costs nothing at draw if it replaces the cell text** (0.33 vs 0.36 s; SVG the same size). It adds about 0.13 s to the build (1000 `Layer` objects, selections, registry). So the size argument against (c) does not hold for texts.
2. An extra layer per cell (cell text and layer both drawn) costs +0.10 s (+28 %) and +50 % SVG size: the cost of drawing 1000 more texts, not of layers.
3. Measuring the content once per layout costs +0.02 s per layout; it runs twice per draw (+0.04 s). Caching (rule 3) removes most of it.
4. **The layout itself is 0.08 s, run twice: about 45 % of a 0.36 s draw.** Independent of this design, running it once per draw is a cheap speed-up (the trigger has laid out already when `Table.draw` calls `_update_positions`). Reported as a separate finding.

## 7. From (b) to (c), and style sheets

(c) means: the cell texts are default content layers (one `TextLayer` per cell, made by `table`); fills and edges are collective layers (as `_CellFills` already is a separate artist); the drawn table is a grid that only lays out boxes from `Sizes`. The path:

1. (b) adds the contract; content layers and cell texts both feed the layout.
2. Cell texts become content layers made by `table` (label `"text"`), one per cell, hidden matplotlib cell texts. Measured cost: build +0.13 s, draw none. `set` text keys go to them (the routing of rule in section 5 becomes the only path); `_span_texts` and `SpanText` fold into it (a span text is a content layer over several cells).
3. Edges move to a collective `_CellEdges` artist, as fills did. matplotlib's `Cell` then draws nothing; the grid needs only `Sizes`, `_do_cell_alignment`, `bbox` scale and `loc` placement (estimate: about 60 lines). The auto font size moves to us.
4. matplotlib's `Table` and blume's become optional: the back end is a grid plus a look. plottable stays wrapped.

Style sheets (named sets of defaults) sit **above the verbs, as an input adapter**, the same place as the Styler reader: a sheet produces calls to public verbs and `Selection.set` per region (body, labels, header levels, titles), plus the header and row styles and the layers it adds (rules). Under (b) a sheet sets cell properties and may add content layers by region. Under (c) a sheet also names the default content layer of a region (e.g. body cells as right-aligned text in tabular figures, labels with an icon). Use as matplotlib's: `mtl.style.use("booktabs")`, `with mtl.style.context(...)`, and `table(..., style=)`. The sheet never reaches into the drawn table, so it does not depend on (b) or (c); (c) only makes "default content" one more key of the sheet.

## 8. Options

| Option | Content | Effort | Risk |
|---|---|---|---|
| **A. Status quo** | Two-line cells by `\n` (one colour); images and icons as decoration; nothing sizes. | none | Use cases 1 to 3 stay out of reach or overlap. |
| **B1. Contract** | Section 2: `set_in_layout`, `get_required_width`, `get_required_height(renderer, width)`, `Table._content`, `CONTENT_ZORDER`, hidden cell text, `set` routing; `TextLayer` and the new `ImageLayer` opt in; plottable refuses. Tests: a two-line content cell grows its row to the measured height; a label column fits an icon plus text; an image row is width / aspect; `align_below` follows. | 2 to 3 days | Low: additive, default output unchanged (no layer is in layout by default). The auto font size gap stays (content may overflow under auto size). |
| **B2. B1 + packers + font follow** | `CellContent` on `offsetbox`; content follows the cell font; content width in `get_required_width` so the auto font size sees it; `icons` and `delta_arrows` get `in_layout=`; one gallery example (value over delta, icon plus text, image). | +2 days | Medium: offsetbox draws slower (0.59 s for 1000 two-line cells vs 0.36 s plain); its `pad` and `sep` are in points, ours in em (convert at the boundary). |
| **C. Everything as layers** | Section 7, steps 2 to 4, after B2. | 1.5 to 2 weeks | High: the cell model changes under the Styler reader, `span`, `SpanText`, blume and every test that reads `cell.get_text()`; exports must read layers. Gains: one model, back ends differ less. |
| **Side item. One layout per draw** | Skip the second `_update_positions` in `Table.draw` when the trigger has run this draw. | about half a day | Low; about 20 % faster draws today, independent of the options. |

## 9. Recommendation

Do **B1 now, B2 next**, keep `Selection.set` on the drawn table's own cells, and decide C later.

Reasons:
- B1 answers the owner's question (two-line cells, images and mixed text grow their row and column) with no change to default output and no change to the Styler path.
- The measurement removes the main cost argument against C for texts (an artist per cell costs no draw time when it replaces the cell text). What remains against C is the size of the change (the cell model under the Styler, `span`, blume, exports), not speed. B1 and B2 build every piece C needs (the contract, routing of text keys, the content band), so C becomes a refactor with a working base, not a redesign.
- Style sheets do not wait for either: they are an adapter above the verbs.

Questions for the owner:
1. Content layers hide the cell text by default (rule 7)? Alternative: the layer draws beside the cell text and both count (harder to size).
2. `set(text=)` on a cell with a content layer: raise (proposed), or set the hidden string silently?
3. A new public band `CONTENT_ZORDER` (2.51) under `span`, and `TextLayer(in_layout=True)` moves there?
4. `CellContent` on matplotlib's `offsetbox` (proposed), or our own small packer?
5. The side item "one layout per draw" as its own roadmap item?
