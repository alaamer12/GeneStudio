# Seams Architecture — GeneStudio Pro

Date-don't-marry: every external capability sits behind one seam we own,
named in project vocabulary. Swap test = change one file.

| Capability | Seam (owned interface) | Implementation | Swap cost |
|---|---|---|---|
| Password hashing | `auth/password_hasher.py` → `PasswordHasher` Protocol | argon2-cffi `PasswordHasher` (Argon2id) | one file |
| Database | `database/db_manager.py` → `DatabaseManager` | duckdb | one file (+migrations) |
| Query building | raw parameterized SQL in repositories | stdlib/sqlite-style `?` | n/a — PyPika dropped |
| Charts | `ui/components/charts/` engine (post-migration; `views/components/charts/` today) | matplotlib OO + TkAgg blit + `.after()` tween scheduler | engine internals only |
| 3D | same engine, `projection='3d'` | mpl_toolkits | one module |
| File import | `utils/file_importer.py` → `FileImporter` ABC/Protocol | FASTA, GenBank, CSV importers | one file per format |
| Export writers | `services/export_service.py` → per-format writer Protocol | CSV/JSON built-in; XLSX openpyxl; PDF reportlab; PNG/SVG matplotlib | one file per format |
| Reports | `services/report_service.py` → template renderers | reportlab PDF + HTML/MD | one file per template |
| Update check | `services/update_service.py` → `UpdateProvider` | GitHub releases via requests | one file |
| Notifications | `services/notification_service.py` | DB table + toast bridge | internal |
| Logging | `utils/logger.py` | stdlib logging | internal |
| Platform dirs | `utils/platform_dirs.py` | platformdirs | internal |
| Network | `utils/network_handler.py` | requests wrapper (update check only) | internal |

## Walls

- `algorithms/` imports nothing from views/services/db — hard wall.
- `views/` never imports `duckdb`, `repositories`, `database` — enforced by
  a CI grep gate (forbidden-import test).
- Third-party types never cross service boundaries: rows→models at the
  repository edge; matplotlib figures stay inside `views/components/charts/`.

## Decisions recorded

- **PyPika: DROPPED.** Zero imports today; repositories already use
  parameterized `?` SQL; a query-builder adds indirection without payoff at
  this scale. Remove dep + `PYPIKA_USAGE.md`.
- **matplotlib retained** as the chart engine (already the incumbent); the
  Recharts-grade layer is built on its OO API, not replaced.
- **No JS chart engine in v1** — pywebview cannot embed in Tkinter
  (maintainer-confirmed), tkwry is alpha/2-star, cefpython3 lacks CPython 3.11
  wheels, tkinterweb/tkhtmlview don't execute JS. Single matplotlib OO +
  TkAgg blitting engine with a custom tween scheduler covers all chart types
  including real-time mode. Full evaluation + verification contract:
  `docs/decisions/0001-chart-rendering-engine.md`.
