# GeneStudio Pro — Software Requirements Specification (SRS)

**Version:** 1.1 (Phase 1 draft — pending approval; rev 2 adds deep-research
findings: chart-engine technology evaluation, repo-hygiene gaps, dormant
infrastructure, spec-doc defects)
**Date:** 2026-12-18
**Status:** Draft for approval
**Scope:** Take GeneStudio Pro from its partially wired state to a complete,
production-quality, testable, releasable Python 3.11 desktop application.

This SRS is grounded in a full static audit of the repository on branch `pro`
(HEAD `1ed4825`, tree identical to `main`). The existing CustomTkinter UI is
treated as **canonical**: every existing control is a binding feature spec.
Where code and docs disagree, code wins; where docs are stale they are listed
in the Documentation Reconciliation section of `ENGINEERING_PLAN.md`.

---

## 1. System Overview

GeneStudio Pro is a local-first desktop application for DNA sequence analysis:
FASTA/GenBank import, sequence operations (GC%, reverse/complement,
reverse-complement, translation), exact and approximate pattern matching
(Boyer–Moore variants, suffix array, Hamming/edit distance), overlap-graph
analysis, interactive visualizations, reports, and multi-format export — all
persisted in a per-user DuckDB database behind an MVVM architecture.

### 1.1 Personas

| Persona | Need |
|---|---|
| Bioinformatics student/educator | Learn algorithms on real sequences; readable, guided UI |
| Researcher | Manage projects/sequences/analyses; reproducible reports & exports |
| Shared-workstation user | Local account isolation so users never see each other's data |

### 1.2 Canonical UI Audit (verified against source)

Classification: **Wired** = handler reaches ViewModel→Service→Repository→DB;
**Partial** = handler exists but is a stub, fake-data, or dead-end;
**No-Op** = control exists, handler is `pass`/missing.

#### Shell (always present)

| Control | Location | Status | Finding |
|---|---|---|---|
| Sidebar nav (12 items) | `views/components/navigation.py` | Wired | All 12 route via `PageManager`; lazy instantiation |
| Breadcrumb label | `views/components/header.py` | Wired | Updated on navigation |
| Global search entry + category filter + dropdown | `header.py` | Wired | `SearchViewModel` → `SearchService` → `SearchEngine`; result click navigates but **does not deep-link** to entity (`main_window.py:130` TODO) |
| 🔔 Notification button | `header.py:75` | **No-Op** | `_show_notifications()` is `pass` — requires notification center/notification_service |
| 👤 User button | `header.py:84` | **No-Op** | `_show_profile_menu()` is `pass` — **this is the canonical "Account" entry point**; requires full local auth/account system |
| Footer status/info/clock | `footer.py` | Wired (display) | `set_status`/`set_info` exist; "No project loaded" never updated by pages |

#### Page inventory

| # | Page (route) | ViewModel | Status | Gaps |
|---|---|---|---|---|
| 1 | dashboard | DashboardViewModel | **Partial** | Stats/activity render from services; quick-action buttons call `handle_quick_action` then only toast "Navigate to…" — **no actual navigation** (`dashboard_page.py:446-481`); `_handle_load_sample`, `_add_action_tooltips` unused/dead |
| 2 | projects | ProjectViewModel | Wired | Create/edit/duplicate/archive/delete/open dialogs present; verify delete cascade + confirmation dialogs wired to UX components |
| 3 | workspace | WorkspaceViewModel | **Partial** | Save/new/edit/copy/cut/paste/undo/redo/import wired; **Open File** (`_handle_open_file`) is a toast stub; **Search in editor** (`_handle_search`) is a toast stub; `text_history.py` undo/redo spec not implemented (uses Tk `edit_undo`) |
| 4 | analysis | AnalysisViewModel | Wired | 9 analysis types, parameter widgets, async run, results display; `_handle_view_templates` needs verification |
| 5 | pattern_matching | PatternMatchingViewModel | Wired | Algorithm select, options, search/cancel, export-format buttons; project dropdown has placeholder comment (`pattern_matching_page.py:385`) |
| 6 | sequence_management | SequenceManagementViewModel | Wired | Import/export/batch ops/tags/metadata/pagination all present |
| 7 | visualization | VisualizationViewModel | **Partial** | Plot-type buttons, source selectors, real-time toggle, export button exist; plots are basic matplotlib (`InteractivePlotCanvas`, `PieChart`, `DonutChart`, `Enhanced3DVisualization`) — **white hardcoded facecolor, no theme sync, no blitting/hover tooltips/legend toggling/animations** required by spec |
| 8 | graph_analysis | GraphAnalysisViewModel | **Partial** | Build/export/3D view wired; placeholder data comment (`graph_analysis_page.py:207`); same chart-engine gaps |
| 9 | reports | — (none) | **No-Op shell** | 109 LOC static UI: template cards, "New Report" button with no handler; needs `report_service`, `ReportViewModel`, report templates, PDF/HTML generation |
| 10 | export | — (none) | **No-Op shell** | 100 LOC static UI: format/source/option controls unbound; needs `export_service`, `ExportViewModel` |
| 11 | settings | — (none) | **No-Op shell** | 342 LOC: theme/color/font slider + 9 preference controls **have zero command bindings**; Save/Reset buttons have no handlers; `SettingsService`+`SettingsRepository` exist but are unused; needs `SettingsViewModel` + `config/default_settings.json` + theme JSONs |
| 12 | help | — (none) | **No-Op shell** | 111 LOC: search entry + static textbox; needs searchable docs index, shortcuts reference, diagnostics (`psutil`), update check |

#### Orphaned / dead code found in audit

| Item | Evidence |
|---|---|
| `viewmodels/main_viewmodel.py` + `models/sequence_model.py` | Imported only by `viewmodels/__init__.py`; no page uses `MainViewModel`. Superseded by per-page VMs + `sequence_model_enhanced.py`. Candidate for removal or repurpose. |
| `utils/integration_tester.py` (940 LOC) | Self-test harness; nothing imports it. Keep as dev tool under `tests/` or wire into help-page diagnostics. |
| `utils/network_handler.py` | Only used by `integration_tester`. Becomes real dependency of `update_service`. |
| `test_sequence_management.py` (repo root) | Manual script outside `tests/`; must be integrated or removed. |
| `data/{analyses,cache,sequences}/` | Runtime-created dirs; **`.gitignore` has no entries for `data/`, `logs/`, `*.db`, `*.duckdb`** — runtime artifacts are committable today. Fix in WS-0. |
| `utils/themed_components.py` + `components/font_settings_panel.py` | Dead chain: `ThemedLabel`/`ThemedButton`/`ThemedFrame`/`ThemedOptionMenu` are imported **only** by `font_settings_panel.py`, which itself is imported by nothing. Either wire the panel into settings or remove both. |
| `utils/pagination.py` (`LazyLoader`, `VirtualScrollManager`, `ChunkedProcessor`) | Built but **unused by app code** — referenced only by the root test script. Sequence management does not paginate today → wire it (FR-8.2) or remove. |
| `ErrorBoundary`/`with_error_boundary` | Imported only by `dashboard_page.py`; the other 11 pages have no error boundary despite the UX-kit mandate. Roll out in WS-6. |
| `LICENSE` file | **Missing** — `pyproject.toml` declares `license = {text = "MIT"}` but no LICENSE file exists in the repo. |
| `pyproject.toml` metadata | `requires-python = ">=3.10"` and classifiers claim 3.10 while `.python-version` pins 3.11 and the mandate is 3.11+; `project.urls` point to fictional `github.com/genestudio/genestudio-pro` (actual remote is the user's repo). Fix in WS-0. |
| `.kiro/specs/foundation-core-integration/requirements.md` | Contains **two different "Requirement 9"** blocks and corrupted text at line ~156 ("both light and dark modesty 19: Dashboard loading states"). Doc defect → fix in WS-9 reconciliation. |

---

## 2. Functional Requirements

Format: **FR-xxx** — requirement; acceptance criteria reference the audit.

### FR-1 Shell & Navigation

- FR-1.1 All 12 sidebar routes load their page, update breadcrumb, persist
  `last_page` via `WindowStateManager`. *(exists — keep)*
- FR-1.2 Header search: debounced real-time results, category filter, keyboard
  navigation, deep-link navigation to the actual entity (project/sequence/
  analysis), search history persistence per account.
- FR-1.3 🔔 button opens a notification center (toast history + action-required
  items) backed by `notification_service` + `notifications` table.
- FR-1.4 👤 button opens the **Account menu**: sign-in/up state, account
  management, lock, sign-out (see FR-7).
- FR-1.5 Footer reflects real state: current project, sequence count, last
  activity; clock retained.

### FR-2 Dashboard

- FR-2.1 Stats cards (projects, sequences, analyses, storage) from real DB
  aggregates; skeleton loaders; empty state for new accounts.
- FR-2.2 Recent-activity feed from `activity_log`, click-through deep-links.
- FR-2.3 Quick actions actually navigate: create project → projects page dialog;
  import FASTA → workspace import; run analysis → analysis page; view reports →
  reports page; load sample → seeds `data/sample.fasta` into a demo project.

### FR-3 Projects

- FR-3.1 CRUD + duplicate + archive/restore + delete with destructive
  confirmation; cascade delete of sequences/analyses/reports (transactional).
- FR-3.2 Search/filter/sort persisted per account; project templates
  (sequence_analysis, genome_assembly, comparative).
- FR-3.3 Import/export project bundle (project JSON + sequence files).

### FR-4 Workspace (sequence editor)

- FR-4.1 File browser over per-account project directories; FASTA multi-import
  with progress + cancel; single-file open (**currently stub**).
- FR-4.2 Sequence editor: header edit, content edit, save/cancel with
  dirty-state dialog; copy/cut/paste/undo/redo.
- FR-4.3 In-editor find with next/prev match and highlight (**currently stub**).
- FR-4.4 `text_history.py`: explicit undo/redo stack for editor content
  (supplements Tk `edit_undo`).
- FR-4.5 Real-time sequence stats (length, GC%, MW, complement preview).

### FR-5 Analysis Tools

- FR-5.1 All 9 advertised analysis types executable on selected sequences,
  async with progress + cancel; results persisted to `analyses`.
- FR-5.2 Parameter validation with inline errors; templates save/load.
- FR-5.3 Result export per-run (JSON/CSV/PNG).

### FR-6 Pattern Matching & Graph Analysis

- FR-6.1 All 6 algorithms (BM bad-char, BM good-suffix, suffix array, inverse
  SA, Hamming, edit-distance variants) with real sequence data; project
  dropdown populated from real projects (**placeholder at
  pattern_matching_page.py:385**).
- FR-6.2 Match highlighting, statistics, per-format result export.
- FR-6.3 Overlap graph: min-overlap + similarity controls, sequence selection,
  adjacency list + interactive graph render, node inspection, export
  (JSON/GraphML/PNG).

### FR-7 Local Accounts & Authentication (offline, same machine)

- FR-7.1 **Sign-up**: username (unique, validated), display name, password with
  strength meter + policy (min length, breach-common denylist optional).
- FR-7.2 **Sign-in**: Argon2id verification (`argon2-cffi`), progressive
  backoff/temporary lock after N failures, "remember me" optional.
- FR-7.3 **Account menu** (👤): profile view/edit, change password
  (re-verify current), fast account switcher, manual lock, sign-out.
- FR-7.4 **Recovery codes**: N single-use codes shown once at creation and on
  regeneration; hashed at rest; reset flow without email/cloud.
- FR-7.5 **Idle session lock**: configurable timeout → lock screen; unlock
  requires password.
- FR-7.6 **Per-account data isolation**: every domain row carries
  `owner_account_id`; all repository queries are account-scoped; settings,
  search index, recents, window state namespaced per account.
- FR-7.7 **Legacy claim flow**: pre-auth databases (rows with NULL owner) are
  claimed non-destructively by the first account created; subsequent accounts
  start empty.
- FR-7.8 **Audit log**: sign-in/out, failures, lockouts, password changes,
  recovery use, account switch — never log passwords/hashes/codes.

### FR-8 Sequence Management

- FR-8.1 Multi-format import (FASTA, multi-FASTA, GenBank `.gb/.genbank`,
  CSV/TSV metadata), export (FASTA, CSV, JSON, XLSX, PDF subset).
- FR-8.2 Library: search/filter/sort, tags, metadata edit, batch
  tag/delete/export, pagination/virtual scroll for large libraries — wire the
  existing-but-unused `utils/pagination.py` (`VirtualScrollManager`,
  `LazyLoader`, `ChunkedProcessor`) rather than building new.

### FR-9 Visualization

- FR-9.1 Plot types (per advanced-analysis spec Req 4.3): line, bar, scatter,
  **heatmap**, pie/donut, **3D surface/scatter**, GC content, nucleotide
  composition, sequence-length distribution — all from real computed data.
- FR-9.1a Multi-source composition (Req 4.5): combine/compare data from
  different sequences and analyses in a single visualization.
- FR-9.2 Shared **interactive chart engine** (see §4.2): hover crosshair +
  clamped tooltip, click-select, zoom/pan/reset, clickable legend toggles,
  smooth tweened animations, dark/light theme sync, HiDPI PNG/SVG export,
  figure lifecycle hygiene.
- FR-9.2a Real-time/sparkline charts reuse the same `ChartCanvas` engine
  with throttled blit updates — one chart stack only.
- FR-9.3 3D overlap/scatter visualization with rotation/zoom/selection.
- FR-9.4 Real-time update mode with throttling; downsample/binned rendering
  for large series.

### FR-10 Reports

- FR-10.1 `report_service`: templates (analysis summary, project overview,
  sequence report, custom builder), PDF (reportlab) + HTML + Markdown output,
  embedded high-DPI charts, run history, save/regenerate/delete.

### FR-11 Export

- FR-11.1 `export_service`: single & batch export — sequences (FASTA/CSV/
  JSON/XLSX), analysis results (CSV/JSON/XLSX), charts (PNG/SVG/PDF), reports
  bundle; progress dialog, overwrite confirmation, per-format options,
  export history; on completion a notification with the file location and an
  "open export folder" action (advanced spec Req 7.5).

### FR-12 Settings

- FR-12.1 `SettingsViewModel` + `SettingsService` + `config/` tree:
  `config/default_settings.json` + per-theme JSONs; settings page controls all
  become live (theme Dark/Light/System, color scheme, font size, autosave,
  line numbers, syntax highlighting, confirm-delete, tooltips, max threads,
  cache MB, debug, logging).
- FR-12.2 Save/Reset per tab + global; validation (threads 1–16, cache 64–2048);
  theme applies app-wide immediately.

### FR-13 Help

- FR-13.1 Searchable docs index (bundled markdown), keyboard-shortcut
  reference, per-algorithm educational guides, system diagnostics page
  (versions, DB path/size, psutil stats), update check via `update_service`
  with offline fallback.

### FR-14 Infrastructure

- FR-14.1 `state_manager`: persist window geometry, last page, open tabs,
  recent files per account; restore on launch.
- FR-14.2 `update_service`: GitHub-release check (requests), semver compare,
  notify via toast/badge; fully offline-safe.
- FR-14.3 `file_importer.py`: importer ABC + FASTA/GenBank/CSV importers
  (extensible per docs).
- FR-14.4 `notification_service` + `notifications` table + center UI.
- FR-14.5 Async executor: all heavy work (algorithms, imports, exports,
  reports) on worker threads with progress/cancel and UI marshaling.
- FR-14.6 Large-file pipeline (advanced spec Req 8): streaming/chunked
  FASTA+GenBank parsing for files larger than RAM budget, computation
  caching for repeated analyses, GC-friendly processing (no unbounded
  intermediate lists), multicore use where algorithms allow (documented
  per-algorithm; `max_threads` setting respected).

---

## 3. Data Model & Persistence

### 3.1 Engine & layout

- DuckDB at `<platformdirs user_data>/GeneStudio/<username>/database/genestudio.db`.
- Per-account project file trees under `.../projects/<account>/<project>/`.
- `config/default_settings.json` + `config/themes/*.json` in repo (shipped) with
  user overrides in DB.

### 3.2 Schema (evolves via migrations — see §3.4)

Existing tables retained: `projects`, `sequences`, `analyses`, `settings`,
`activity_log`. New/changed:

| Table | Purpose | Key columns |
|---|---|---|
| `accounts` | Local users | `id, username UNIQUE, display_name, password_hash (argon2), created_at, status, failed_attempts, locked_until` |
| `recovery_codes` | Password reset | `id, account_id, code_hash, used_at, created_at` |
| `auth_audit_log` | Security audit | `id, account_id, action, detail, timestamp` |
| `notifications` | Notification center | `id, account_id, kind, title, body, read_at, created_at` |
| `reports` | Generated reports | `id, account_id, project_id, name, template, format, file_path, created_at` |
| `exports` | Export history | `id, account_id, kind, file_path, params, created_at` |
| `search_history` | Per-account search | `id, account_id, query, used_at` |
| `schema_migrations` | Migration ledger | `version INTEGER PK, applied_at` |

**Ownership model:** add `owner_account_id INTEGER` (nullable for legacy) to
`projects`, `sequences`, `analyses`, `settings` (or scope settings keys by
`account_id` prefix — decided in architecture doc), `reports`, `notifications`,
`exports`, `search_history`, `activity_log`. All repository reads/writes are
account-scoped; services receive `account_id` from the session context, never
from UI input.

### 3.3 Transactions & queries

- Multi-step writes (project delete cascade, account claim, report+file write)
  in explicit transactions.
- 100% parameterized queries (`?` placeholders). **PyPika removed** — see plan.
- Connection lifecycle: singleton `DatabaseManager`, per-thread pooled
  connections, `close_all_connections()` on shutdown via `atexit` + window
  `WM_DELETE_WINDOW` hook; lock-conflict detection → actionable toast.

### 3.4 Migrations

`schema_migrations` table + ordered idempotent migration functions
(`migrations/001_init.py` …). Startup runs pending migrations in a transaction;
version stamped in `PRAGMA user_version` as secondary guard. Rollback = restore
from `backup_database()` snapshot taken pre-migration.

---

## 4. Architecture Suite (summary — full specs in `docs/architecture/`)

### 4.1 Layering (binding)

```
Views/Pages ──events──▶ ViewModels ──▶ Services ──▶ Repositories ──▶ DuckDB
     ▲                      │              │             │
     └──── state dict ──────┘              └─ algorithms/ (pure, no I/O deps)
```

- Views never import services/repositories/duckdb. ViewModels never touch
  widgets or SQL. Services own business rules + transactions. Repositories own
  SQL only. `algorithms/` stays pure functions — educational clarity preserved.
- New `auth/` package: `account_service`, `password_hasher` (argon2-cffi seam),
  `session_context` (current account provider), `audit_log`.

### 4.2 Interactive chart engine — decided (see `docs/decisions/0001`)

**Requirement:** Recharts-grade interactivity + smooth animation inside
CustomTkinter. Full options evaluation lives in
`docs/decisions/0001-chart-rendering-engine.md`; summary:

- **Selected:** single matplotlib OO engine — `ui/components/charts/`
  (pre-migration: `views/components/charts/`). JS-embedded charts are
  impossible in practice: pywebview can't embed in Tkinter (maintainer-
  confirmed), tkwry is alpha/2-star, cefpython3 lacks CPython 3.11 wheels,
  tkinterweb/tkhtmlview don't execute JS. Matplotlib blitting measures
  ~700+ fps for chart artists — the "slow animation" reputation is a
  pyplot/`FuncAnimation` misuse problem, not an engine limit.
- **`ChartCanvas(ctk.CTkFrame)`**: `Figure`/`Axes`/`FigureCanvasTkAgg`,
  `copy_from_bbox`/`restore_region` blitting, `motion_notify_event` hover
  controller, clamped tooltip overlay (CTk label), click-select,
  zoom/pan/reset toolbar, legend toggle, `.after()` **tween animation
  scheduler** (`AnimationScheduler`, ease-out cubic, injectable clock for
  deterministic tests, cancel-on-destroy, `ReducedMotion` → instant render),
  theme adapter reading `theme_manager`, `save_png/save_svg/pdf` export,
  mandatory `plt.close`.
- **Animation verification contract**: structured lifecycle logs
  (`chart.animation.start/frame/done/cancel`) + headless frame-step tests
  asserting artist-property interpolation — proves animation without a
  display.
- **Real-time mode** reuses `ChartCanvas` with throttled blit updates — no
  second chart stack.
- Downsample policy: >5k points → LTTB-style binning (documented,
  deterministic).
- All existing chart components (`InteractivePlotCanvas`, `PieChart`,
  `DonutChart`, `AreaChart`, `Enhanced3DVisualization`) refactored onto this
  engine or wrapped by it — no parallel chart stacks.

### 4.3 Typing strategy (`/typing` — tiers + harden, Python 3.11)

- New `types/` package implementing the three tiers:
  - **Tier 1 primitives**: `SequenceStr` (validated ACGTN… alphabet),
    `AccountId`, `ProjectId`, `FilePath` (pathlib-backed), `DnaSequence` —
    the only places raw `str`/`int`/`Path` are named for domain use.
  - **Tier 2 brands**: `NewType`/`Annotated` brands per domain concept with one
    creation point each (`to_sequence()`, `to_account_id()`).
  - **Tier 3 shapes**: frozen slotted dataclasses / tagged unions for
    `AnalysisResult`, `SearchHit`, `ChartSeries`, `Account`, `Project`.
- Boundary validation at: FASTA/GenBank parsers, file dialogs, DB row→model
  mapping, settings JSON load, auth inputs. Interior code is brand-typed;
  `mypy --strict`-ish config (pragmatic strict: `disallow_untyped_defs`,
  `warn_return_any`, etc.) enforced in CI.
- Note: `pythonic` skill targets 3.12+ idioms; project pins 3.11 — use
  `typing.Protocol`, `dataclass(slots=True)`, `Self`, `TypeAlias`; avoid
  PEP 695 `class X[T]`/`type` statements (3.12+) — use `Generic[T]`/`TypeAlias`.

### 4.4 Error contract

- Hierarchy: `GeneStudioError` → `DomainError`, `ServiceError`,
  `RepositoryError`, `AuthError`, `ValidationError`, `ExternalServiceError`.
  Services return `Result[T, ServiceError]`-style tuples **or** raise typed
  errors caught at the ViewModel boundary — pick one per layer boundary and
  document (recommend: repositories raise typed errors; services catch →
  `tuple[bool, T|str]` user messages as today; ViewModels map to toasts).
- User-facing messages via `show_error/show_warning`; full diagnostics to
  `logs/` via `utils/logger.py` structured logging. No silent `except: pass`
  (existing `__del__` cleanup blocks grandfathered but cleaned where touched).

### 4.5 Concurrency

- `utils/async_executor.py` retained; all heavy ops run there; UI updates via
  `after(0, ...)` marshaling; cancellable tasks registry; progress callbacks.
- DuckDB: single-writer assumption — all DB access on worker threads goes
  through `DatabaseManager` pool; UI-thread reads allowed (DuckDB handles
  concurrent readers); document the single-process lock (`genestudio.db.lock`
  advisory file) to prevent two app instances corrupting state.

---

## 5. Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| NFR-1 | Cold start to interactive dashboard | < 3 s on mid-range hardware |
| NFR-2 | UI thread never blocks > 100 ms on any user action | verified by instrumented tests |
| NFR-3 | 50 MB multi-FASTA import completes without UI freeze | progress + cancel, chunked parse |
| NFR-4 | Chart hover/animation: ≥ 30 fps effective, no event-loop stutter | blitting; verified manually + smoke tests |
| NFR-5 | Memory: steady-state < 500 MB with 10k-sequence library; figures closed on navigation | `tracemalloc` spot checks |
| NFR-6 | Offline-first: 100% functionality without network; update check fails silently | airplane-mode test |
| NFR-7 | Security: Argon2id (OWASP params), `hmac.compare_digest`, no plaintext secrets anywhere, recovery codes hashed | security review checklist |
| NFR-8 | Accessibility: keyboard-navigable all pages, tooltips on all controls, focus visible, min window 1200×700 | manual checklist + tests |
| NFR-9 | Cross-platform paths via `platformdirs`; no hardcoded separators | Windows/macOS/Linux smoke |
| NFR-10 | Test suite: unit + property + integration + E2E green in CI headless | CI gate |
| NFR-11 | Large-file pipeline: 50 MB+ multi-FASTA streams/chunks without holding full parse in memory; GC pressure bounded | `tracemalloc` + RSS spot checks (advanced spec Req 8) |
| NFR-12 | Repeated identical analyses served from cache; cache invalidation on data change | integration test |
| NFR-13 | Every page wrapped in `ErrorBoundary`; zero unhandled exceptions reach the Tk mainloop | E2E fault-injection test |

---

## 6. Verification & Traceability

| Layer | Tooling | Covers |
|---|---|---|
| Unit | `pytest` | algorithms, models, validators, auth crypto, migrations |
| Property | `hypothesis` | all `*`-marked spec properties (M1+M2), sequence ops invariants |
| Integration | `pytest` + temp DuckDB | repositories, services, migrations, auth flows, account isolation |
| E2E | `pytest` + CustomTkinter in-process (offscreen where possible) | every page mount, control wiring, chart interactions, full user journey |
| Static | `ruff`, `mypy`, `uv build` | lint/format/types/package |
| CI | `.github/workflows/ci.yml` | lint → typecheck → unit/property → integration → build (GUI E2E on Windows runner or xvfb) |

Headless strategy: ViewModel/Service/Repository tests need no display;
widget tests instantiate `ctk.CTk` only under a display guard
(`pytest.mark.gui`, skipped when `DISPLAY`/Windows session absent); chart
engine tested via matplotlib `Agg`-backed figure tests plus optional GUI lane.

---

## 7. Explicit Non-Goals (v1)

- No cloud sync, accounts server, or remote auth — local only.
- No plugin system beyond settings-as-data; no report template designer beyond
  the built-in + custom-field builder scope in FR-10.
- No macOS/Linux packaging polish beyond path safety (Windows is primary).
- No RNA/protein-specific pipelines beyond what algorithms already accept.
