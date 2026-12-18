# Accessibility Architecture — GeneStudio Pro

Desktop scope (Tkinter limits acknowledged; we implement what the toolkit allows).

## Requirements

- **Keyboard completeness:** every action reachable without mouse; visible
  focus indication (`highlightthickness`/border color via theme); logical
  Tab order; Esc cancels dialogs and in-progress operations where safe.
- **Tooltips:** every icon-only button and non-obvious control has a themed
  tooltip (existing `themed_tooltips` system); `show_tooltips` setting gates
  non-essential ones only.
- **Contrast:** theme palette meets WCAG AA for text/surface pairs in both
  dark and light modes; verify the 4 color schemes (Blue/Green/Purple/Red).
- **Reduced motion:** `reduced_motion` setting disables chart entry
  animations, shimmer loops, and transitions → instant render.
- **Text scaling:** font-size setting (10–20pt) applies app-wide via
  `theme_manager` font roles (default/header/monospace).
- **Cognitive load:** one primary action per page header; destructive actions
  visually distinct (DangerButton); progress always communicated.
- **Screen-reader reality:** Tkinter has no accessibility bridge; we commit to
  keyboard + tooltip + contrast completeness and document the limitation.

## Verification

Manual checklist per release + automated smoke: tab-order traversal test,
focus-visibility assertion, tooltip presence audit (every `IconButton` has a
`ToolTip`), palette contrast script (compute ratios from theme JSON).
