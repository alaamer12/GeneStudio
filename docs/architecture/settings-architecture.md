# Settings Architecture — GeneStudio Pro

**Model:** settings-as-data (OCP-clean): descriptors in
`config/default_settings.json`, user overrides in DuckDB `settings` table
scoped by `account_id`, runtime cache in `SettingsService` with
invalidate-on-write. No plugin system — the four growth extensions are:
add item (JSON row), add category (JSON section), add scope (account/global),
add UI tab (settings page section) — none require shared-code edits beyond
the declared extension points.

## Layers

- `config/default_settings.json` — shipped defaults (theme, fonts, autosave,
  confirm-delete, tooltips, threads, cache MB, debug, logging, export dir,
  reduced-motion, chart animation, page size).
- `config/themes/{dark,light,system}.json` + `config/color_schemes/*.json` —
  consumed by `theme_manager` (extend it to load these files; today colors
  are hardcoded in `ThemeConfig`).
- `SettingsService` (exists — extend): typed getters/setters already present;
  add `get_all()`, `reset_category()`, `export/import`, change notification
  (`on_change` callbacks → `theme_manager.apply`, font panel refresh).
- `SettingsViewModel` (new): binds every settings-page control; validates
  (threads 1–16, cache 64–2048, font 10–20); dirty tracking; Save/Reset.
- `SettingsPage` (exists — rewire): all controls get `command=`/`trace_add`
  to the VM; theme change applies live via `ctk.set_appearance_mode` +
  `theme_manager`.

## Rules

- Unknown keys ignored on load (forward-compat); schema versioned inside JSON.
- Settings never store secrets; export dir validated as writable path.
- Window-state file stays in platformdirs per account
  (`window_state_<account>.json` or namespaced subdir).
