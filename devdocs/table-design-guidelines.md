# Table design guidelines

Rules for static data tables in reports, used by the gallery section `examples/design/`. Each rule names its sources with a locator. `[V]`: a research agent read the quoted text on the page (2026-12-18). `[U]`: not checked against the source itself. Principles only: the gallery never names, copies or imitates the visual identity of an organization.

Sources:
- Few, S. (2012). *Show Me the Numbers*, 2nd ed., ch. 8 "Table Design". Analytics Press.
- UNECE (2009). *Making Data Meaningful Part 2: A guide to presenting statistics*. ECE/CES/STAT/NONE/2009/3.
- UK Government Analysis Function, "Data visualisation: tables", <https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-tables>, and "Releasing statistics in spreadsheets", <https://analysisfunction.civilservice.gov.uk/policy-store/releasing-statistics-in-spreadsheets/>.
- Remshard, M. and Queenborough, S. A. (2023). "Design of tables for the presentation and communication of data in ecological and evolutionary biology". *Ecology and Evolution* 13(7): e10062, <https://pmc.ncbi.nlm.nih.gov/articles/PMC10346464>.
- Schwabish, J. (2020). "Ten Guidelines for Better Tables". *Journal of Benefit-Cost Analysis* 11(2): 151–178, doi:10.1017/bca.2020.11. Read only through a secondary summary, so `[U]`.
- Statistics Canada, "Standard table symbols", <https://www.statcan.gc.ca/en/concepts/definitions/guide-symbol>.
- Eurostat, "Tutorial: Rounding of numbers", <https://ec.europa.eu/eurostat/statistics-explained/index.php/Tutorial:Rounding_of_numbers>.

| # | Rule | Sources |
|---|---|---|
| G1 | Right-align numbers, and align each column header like its numbers. | [V] Few p. 171, p. 173; Analysis Function, tables, "Comparing numbers" |
| G2 | Left-align text, including codes that only identify something. | [V] Few p. 172; Remshard & Queenborough §2.1.1 |
| G3 | Give every value in a column the same number of decimals, totals included. | [V] Analysis Function, tables, "Comparing numbers"; UNECE p. 15 §3.4, p. 16 |
| G4 | Show no more precision than the message needs. | [V] Few p. 175; UNECE p. 14 §3.3; Eurostat, rounding tutorial |
| G5 | Use thousand separators; give all digits the same width (tabular figures) and keep negatives aligned. | [V] Few p. 174, p. 177; UNECE p. 14; Analysis Function, tables |
| G6 | Put units and scale in the header or the title, not in each cell. | [V] Analysis Function, spreadsheets; UNECE p. 13 §3.3; Remshard & Queenborough §2.2.2; Few p. 174. [U] Schwabish guideline 4 |
| G7 | Use few thin horizontal rules (top, under the header, above totals, bottom) instead of a grid; avoid vertical lines. | [V] Few pp. 161–162; UNECE p. 16; Analysis Function, tables, "Gridlines"; Remshard & Queenborough §2.2.1 |
| G8 | Separate rows and columns mainly by white space; keep the table only as wide as its content. | [V] Few pp. 158–159; UNECE p. 14 |
| G9 | Group related columns under a spanning header, and row groups by space or a divider. | [V] Few p. 157, p. 173. [U] Schwabish guideline 9 |
| G10 | Highlight only what matters, subtly (bold, one light fill, a border); colour is never the only signal. | [V] Few pp. 163–164; Analysis Function, tables, "Shading". [U] Schwabish guideline 7 |
| G11 | Use zebra stripes only where white space is not enough, and keep them very light. | [V] Few p. 163; UNECE p. 16 |
| G12 | Put totals at the bottom or the right; mark them quietly (a rule, space, bold). | [V] Analysis Function, tables, "Summary rows and columns"; Few p. 180 |
| G13 | Sort rows meaningfully: natural or standard order, by value for a ranking, alphabetical only for lookup. | [V] Few p. 170; Analysis Function, tables, "Ranking categories"; UNECE p. 14 |
| G14 | Give a title (what, where, when), define terms in footnotes, and put the source under the table. | [V] UNECE p. 13 §3.3; Analysis Function, tables, "Source" and "Footnotes" |
| G15 | Leave no data cell blank: mark missing values with one defined symbol, formatted like the data. | [V] UNECE p. 14; Statistics Canada, table symbols; Analysis Function, spreadsheets |

Where sources disagree:
- Thousand separator: a comma (Analysis Function, Few) or a space (UNECE, Eurostat). The gallery uses a comma.
- Title: descriptive, without verbs (UNECE p. 13), or a headline that states the message (Analysis Function, recommended; Remshard & Queenborough §2.3.4).
- Missing-value symbols: Statistics Canada uses `.` and `..`; the Analysis Function forbids them and asks for shorthand in square brackets, e.g. `[x]`.
- Footnotes: the Analysis Function says to avoid them when possible.
- Merged (spanning) header cells are not accessible in spreadsheets (Analysis Function); a drawn figure is not affected, but its data should also be published as a plain table.

The Few chapter and the UNECE guide were read from third-party copies; cite the publications. Tufte, APA 7 and the Chicago Manual are not used: no citable page text was found.
