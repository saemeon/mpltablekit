# Design: the table frame

Status: built (2026-12-18); drawn by mplfigurekit since 2026-12-29. Roadmap item "Table frame" under "From DataFrame to polished table".

## Goal

`mtl.table` draws the grid. What surrounds the grid (title, notes, footnote list, source) belongs to a frame around it, as LaTeX separates `tabular` (the grid) from the `table` environment (caption, placement) and `threeparttable` (notes under the table). Owner decision (2026-12-18): title and source are not arguments of `mtl.table`. Coordinator choice: the frame is reached as `t.frame`.

## What the frame holds

From the top down:

| Part | Set with | Default look |
|---|---|---|
| Title | `t.frame.set_title(text)` | bold, `fontsize="large"`, left, 4 pt above the table, not wrapped |
| Notes above | `t.frame.add_note(text, side="above")` | `fontsize="small"`, between the title and the table |
| (grid) | `mtl.table` | |
| Footnote list | `sel.add_footnote(text)` | `fontsize="small"`, left |
| Notes below | `t.frame.add_note(text)` | `fontsize="small"`, left |
| Source | `t.frame.set_source(text)` | `fontsize="small"`, left, always last |

- The footnote list and the notes below stack in the order they were added, as `add_note` and `add_footnote` did before. The source is always the last line, whenever it was set.
- Above the table, notes stack upwards from the table in the order added; the title is always the top line.
- `set_title` and `set_source` replace an earlier title or source; `None` removes it.
- Read access: `t.frame.title`, `t.frame.source` (a `TextLayer` or None), `t.frame.notes` (the note layers, both sides, in the order added), `t.frame.footnotes` (the footnote list layer or None).

## Wrapping

Notes, the footnote list and the source wrap at the table's drawn width, at each draw and each layout: `mplfigurekit.Frame` breaks a line between words where the next word would reach past the table width. Explicit `\n` stay. A word longer than the width is not split. The string of the text stays as given. `wrap=False` turns this off. The title wraps only with `wrap=True`: `tight_layout` measures each text at the table width before the layout (the axes at its default size, often narrower), keeps space for the extra lines, and the table then grows. A title close to the table width would then leave an empty line in every example (seen in the design gallery: 465 px before, 570 px after). For long notes the same holds; calling `tight_layout` twice fits them.

`Table.add_note` (and `mtl.add_note`) keep their behaviour: no wrapping, and the stacking order above. Notes above the table now stack too instead of overlapping.

## Relation to existing functions

- `mtl.add_note` / `Table.add_note`: kept. A note added there is one of `t.frame.notes`. `t.frame.add_note` is the same with wrapping on.
- `add_footnote`: unchanged; its list is reachable as `t.frame.footnotes` and wraps.
- One `mplfigurekit.Frame` per table, in the axes from the first text on. `Frame._arrange` gives it the rows, by the role of each text (`"title"`, `"subtitle"`, `"note"`, `"footnotes"`, `"source"`) and the order added. The kit measures, wraps, places and draws; it follows the box of the cells (`_TableBox`).

## Coverage against other tools

- great_tables: `tab_header(title, subtitle)` → `set_title` (no subtitle yet); `tab_footnote` → `add_footnote`; `tab_source_note` → `set_source`. great_tables renders footnotes above the source notes (`[V]` `_utils_render_html.py`, `create_footer_component_h`: "Add footnotes if they exist (above the source notes, as in gt)"); the frame does the same.
- LaTeX: `\caption` above the tabular → title; `threeparttable`'s `tablenotes` → footnote list and notes; a "Source:" line at the end of the notes → source. Placement (`[htbp]`) is the figure's job in matplotlib. Table numbering (`Table 1:`) is left to the user's title text.

## Left out (ideas)

- Subtitle (great_tables `tab_header(subtitle=)`), a table number, a caption below the table.
- A hanging indent for wrapped footnote lines. The kit can do it with a column for the marks, but the footnote list would then be several texts, and `layer.notes` is one.
