# UI Architecture — GeneStudio Pro

**Toolkit:** CustomTkinter 5.2.x (pinned `<6`; 6.0 changes click/focus/dropdown
semantics — evaluate as a separate migration). Single dark-first theme with
light/system modes via `theme_manager` + `config/themes/*.json`.

## Canonical grammar (binding — existing UI is canon)

- Shell: `Header` (breadcrumb + search + 🔔 + 👤) / `NavigationSidebar`
  (5 sections, 12 routes) / `Footer` (status/info/clock) / `PageManager`
  (lazy pages + history).
- Page anatomy: header row (title + primary action) → filter/toolbar row →
  content (cards, tables, plots) → optional detail pane.
- UX kit (mandatory on every data surface): `Skeleton*` while loading,
  `EmptyState*` when empty, `ErrorBoundary` per page, `show_*` toasts for
  feedback, `ConfirmDialog`/`DestructiveActionDialog` for destructive actions,
  `create_tooltip`/`create_info_button_with_tooltip` on non-obvious controls.
- Spacing/color/typography tokens come from `theme_manager`; no hardcoded hex
  in pages (existing violations get fixed when pages are touched).

## New screens required by canonical controls

| Screen | Entry point | Contents |
|---|---|---|
| Sign-in / Sign-up | first run, 👤 menu, lock screen | credential forms, strength meter, error states |
| Account management | 👤 menu | profile edit, change password, switcher, lock, sign-out, recovery codes, delete |
| Session lock | idle timer / manual | password-only unlock |
| Notification center | 🔔 | list, mark-read, clear, deep-links |
| Recovery flow | sign-in "Forgot password" | code entry → new password |

All styled with the same components/palette; modal (`CTkToplevel` + `grab_set`)
for dialogs, full-frame swap for auth gates.

## Interaction rules

- Every button has a handler; every handler reaches a service or navigates.
  Zero `pass` stubs, zero "would appear here" toasts in shipped code.
- Destructive actions always confirm (respect `confirm_delete` setting).
- Keyboard: Ctrl+S save, Ctrl+N new, Ctrl+F search/focus, Esc closes
  dialogs/cancels; tab order logical; tooltips on all icon-only controls.
- Responsive: min 1200×700; tables paginate/virtualize; plots resize
  debounced.
