# Display Architecture — GeneStudio Pro

## Notation rules (sequence/bio data surfaces)

| Surface | Notation | Rule |
|---|---|---|
| Sequence viewer/editor | monospace, uppercase canonical, line-wrap 60/80 cols user setting | preserve user case on edit; display canonical |
| Headers/IDs | proportional UI font, truncate middle with tooltip | full value in tooltip/status bar |
| Numbers (GC%, distances, sizes) | grouped, unit-suffixed (e.g. `1,234 bp`, `42.3%`) | single formatter in `utils/formatting.py` (new) |
| Positions/match coords | 1-based in UI, document 0-based internals | consistent across pattern-matching + graph pages |
| Dates | locale short date + 24h time in tooltips | stored UTC ISO in DB |
| Charts | axis ticks: plain or scientific by magnitude; tooltips: exact values | theme-aware tick labels |

## Container budgets

- Tables: paginate (default 50/page, user-selectable) or virtual-scroll beyond
  500 rows; never render > 500 row widgets.
- Sequence editor: cap live-rendered lines; chunk very large sequences with
  lazy viewport rendering.
- Lists/dropdowns: cap suggestions at 10 (search already does); "show all"
  behind explicit action.
- Plot point counts: > 5 000 → deterministic LTTB binning before render.

## Fallback ladders

- Missing chart data → `EmptyResults` state (not a blank canvas).
- Missing icon/emoji → text label still present (emoji are decorative only).
- Theme JSON missing/corrupt → built-in defaults + warning toast once.
