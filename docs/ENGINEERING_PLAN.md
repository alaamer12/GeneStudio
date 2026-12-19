# GeneStudio Pro — Engineering Plan (Phase 1)

**Date:** 2026-12-18 · **Basis:** `docs/SRS.md` + `docs/architecture/*` + full
static audit of branch `pro`.

---

## 1. Gap Analysis → Ordered Workstreams

Dependency-ordered. WS = workstream; → = depends on.

| WS | Scope | Depends on |
|---|---|---|
| **WS-0 Foundations** | **Topology migration first** (`docs/architecture/topology.md` §9): `src/genestudio/` package-ization, tier renames (`views/`→`ui/` +`viewmodels/`, `models/`→`domain/`, `repositories/`+`database/`→`persistence/`, `utils/`→`platform/` purified, new `auth/`), import-linter + boundary-test ratchet, `AGENTS.md`; then pyproject deps (add/remove/pin per §3.6) **+ metadata fixes** (`requires-python >=3.11`, classifiers, `project.urls`, src-layout build), `LICENSE` (MIT), `.gitignore` runtime entries (`data/`, `logs/`, `*.db`, `*.duckdb`), `config/` package data, `types/` package (primitives/brands/shapes leaf per language-architecture), ruff+mypy+pytest config, conftest, CI skeleton, `utils/formatting.py`→`platform/`, `state_manager`, `file_importer` ABC, dead-code disposition | — |
| **WS-1 Persistence hardening** | migrations framework, `owner_account_id` columns, account-scoped BaseRepository, single-instance lock, shutdown lifecycle, settings `account_id` | WS-0 |
| **WS-2 Auth & accounts** | `auth/` package (hasher seam, service, session context, audit), accounts/recovery/auth_audit tables, sign-in/up/lock/recovery/account-management UI from 👤 button, legacy claim flow, startup auth gate | WS-1 |
| **WS-3 Shell completion** | 🔔 notification center + `notification_service` + `notifications` table; search deep-linking + `search_history`; dashboard quick-action navigation + load-sample; footer real state | WS-1, WS-2 (account scoping) |
| **WS-4 Settings** | `SettingsViewModel`, settings page full wiring, `default_settings.json` + theme JSONs, theme_manager file loading, reduced-motion flag | WS-0, WS-1 |
| **WS-5 Chart engine** | Single matplotlib engine per `docs/decisions/0001` + SRS §4.2: `ui/components/charts/` `ChartCanvas` + `AnimationScheduler` (injectable clock, lifecycle logs, cancel-on-destroy, reduced-motion); hover/legend/zoom/theme/export; refactor all existing chart components onto it; wire visualization + graph_analysis + dashboard charts to real data; real-time mode = throttled blit on same engine | WS-0, WS-4 (theme/reduced-motion flags) |
| **WS-6 Page completion** | reports (`report_service` + templates + PDF/HTML/MD + `ReportViewModel`), export (`export_service` + writers + `ExportViewModel` + completion notifications/open-folder), help (searchable docs index, shortcuts, diagnostics, update check via `update_service`), workspace stubs (open-file dialog, in-editor find, `text_history`), pattern-matching project dropdown, analysis templates, **`ErrorBoundary` rollout to all 12 pages**, **wire `utils/pagination.py` into sequence management** | WS-1..WS-5 as relevant |
| **WS-7 Sequence mgmt formats** | GenBank + CSV importers/exporters, XLSX export writer | WS-0, WS-6 |
| **WS-8 Test completion** | all `*` hypothesis properties, repo-root script → `tests/`, integration suites (migrations, auth, isolation), GUI/E2E lane, fixtures factory | WS-1..WS-7 (parallel-safe per area) |
| **WS-9 Docs & release** | README rewrite, steering/docs reconciliation, spec checkboxes verified, **lint-debt sweep** (159 ruff findings ignored in `pyproject.toml` pending burn-down: B904/RUF013/F841/SIM*/B905/B007/RUF001/RUF022/RUF059 - re-enable per rule as files are touched), `uv build`, version bump, release notes | all |

**Critical path:** WS-0 → WS-1 → WS-2 → WS-3 → (WS-5 ∥ WS-4) → WS-6 → WS-8 → WS-9.

---

## 2. Prioritization

### Pre-release must-haves

1. **WS-0 + WS-1** — nothing else is safe without migrations, account scoping,
   and a working toolchain gate.
2. **WS-2 auth** — canonical 👤 control demands it; isolation model must land
   before more features write account-owned rows.
3. **WS-3 shell** — 🔔 and search deep-links are visible broken UI today.
4. **WS-4 settings** — small, high-visibility, unblocks theme/reduced-motion
   needed by WS-5.
5. **WS-5 chart engine** — largest single risk; start early, land behind the
   existing pages incrementally.
6. **WS-6 pages** — reports/export/help are 100% missing backends.
7. **WS-8 core lanes** — unit/property/integration must be green; GUI E2E at
   least smoke-level per page.
8. **WS-9 docs + build** — release gate.

### Post-release polish (explicitly deferred)

- GenBank/CSV/XLSX breadth beyond FASTA+CSV+JSON (WS-7 core stays; exotic
  formats later).
- Report template designer beyond built-ins + field builder.
- customtkinter 6.0 migration evaluation.
- DuckDB 2.x advanced features (httpfs etc.) — n/a.
- macOS/Linux packaging & signing.
- `integration_tester.py` promotion into help diagnostics (nice-to-have).

---

## 3. Engineering Hygiene Plan

### 3.1 Documentation reconciliation (disposition table)

| File | Disposition |
|---|---|
| `README.md` | **Rewrite** — CustomTkinter, DuckDB, Py3.11, uv, local accounts, real features; drop PyQt/NetworkX/gui-dir claims |
| `docs/SRS.md`, `docs/architecture/*`, `docs/ENGINEERING_PLAN.md`, `docs/decisions/0001-*.md` | **Created** (this phase) — become canon |
| `docs/architecture/topology.md` | **Created** — Topology ADR; governs all folder placement |
| `AGENTS.md` (root) | **Created** — tier contracts + boundary rules |
| `docs/IMPLEMENTATION_PLAN.md` | **Archive** → `docs/archive/` (superseded by SRS+plan) |
| `docs/TECHNICAL_ARCHITECTURE.md` | **Archive** — SQLite error + stale "backend disconnected" claims; replaced by `docs/architecture/*` |
| `docs/QUICK_SUMMARY.md` | **Archive** — stale status snapshot |
| `docs/UX_COMPONENTS_REFERENCE.md` | **Update** — mark UX components implemented; refresh component list |
| `.kiro/steering/product.md` | **Update** — status section → post-M1/M2 reality |
| `.kiro/steering/tech.md` | **Update** — dependency list sync with pyproject; uv commands; drop "planned" deps that landed |
| `.kiro/steering/structure.md` | **Update** — add types/, auth/, charts/, config/, migrations/, services additions, utils additions |
| `.kiro/steering/implementation.md` | **Update** — milestone status; remaining = M3/M4 + auth + chart engine |
| `.kiro/steering/ux-patterns.md` | **Keep** — still accurate guidance |
| `.kiro/steering/APPLICATION_STATE_MANAGEMENT.md` | **Update** — per-account state paths |
| `.kiro/steering/PYPIKA_USAGE.md` | **Delete** — PyPika dropped |
| `.kiro/specs/*/tasks.md` | **Update checkboxes only after verification** — never check unrun work |
| `test_sequence_management.py` (root) | **Move** → `tests/` or delete after porting coverage |
| `LICENSE` | **Create** — MIT text matching `pyproject.toml` declaration |
| `.kiro/specs/*/requirements.md` | **Update** — fix duplicate "Requirement 9" + corrupted line ~156 in foundation spec |
| `utils/themed_components.py`, `components/font_settings_panel.py` | **Delete or wire** — dead chain; wire panel into settings page if font-preview UX is wanted, else remove both |
| `utils/pagination.py` | **Keep + wire** — not dead code, dormant infrastructure (FR-8.2) |
| `viewmodels/main_viewmodel.py`, `models/sequence_model.py` | **Delete** — superseded; only referenced by `viewmodels/__init__.py` |
| `utils/integration_tester.py`, `utils/network_handler.py` | **Keep** — tester stays as dev tool (optionally surfaced in help diagnostics); `network_handler` becomes `update_service` dependency |

### 3.2 PyPika decision: **DROP**

Justification: zero imports in code; repositories already emit parameterized
`?` SQL with correct escaping; PyPika adds a builder layer whose benefit
(readable complex queries) doesn't justify a dependency + doc surface at this
scale. Execution: remove from `pyproject.toml`/`requirements.txt`/`uv.lock`
(`uv remove pypika`), delete `PYPIKA_USAGE.md`, update `structure.md` mention.

### 3.3 Test strategy

- Port every `*`-marked property test in both spec `tasks.md` files into
  `tests/` (they're specified, not written).
- Move `test_sequence_management.py` → `tests/test_sequence_management.py`,
  convert prints to asserts/pytest.
- New suites: `tests/unit/`, `tests/property/`, `tests/integration/`,
  `tests/e2e/` + `tests/fixtures/` factory.
- GUI lane: session-scoped `CTk` root in `conftest.py`, `pytest.mark.gui`,
  teardown cancels `.after()` chains; CI runs GUI lane on `windows-latest`
  (native display) — simplest reliable headless strategy for CustomTkinter.
- Chart tests: figure-level (Agg) for math + GUI-marked smoke for canvas.

### 3.4 Packaging & release

- `uv build` → **`src/genestudio/` layout** per `docs/architecture/topology.md`
  (hatchling or setuptools src-layout); `config/` defaults ship as package
  data via `importlib.resources`; verify wheel contains package + data.
- Versioning: semver from `main.py __version__`; tag releases `vX.Y.Z`.
- Entry point: `python -m genestudio`? — keep `main.py` + console script
  `genestudio = "main:main"` via `[project.scripts]` once package name settles
  (`genestudio` vs `genestudio_pro` — decide in WS-0, currently mixed).
- Installer: pragmatic — `uv tool install` / pipx for solo scale; PyInstaller
  spec as optional later milestone (post-release).

### 3.5 DuckDB & repository hardening

- Migrations: `migrations/001_baseline.py` (current schema) → `002_accounts.py`
  → …; `schema_migrations` ledger; pre-migration backup; `user_version` guard.
- `owner_account_id` retrofit: migration adds nullable column, legacy rows →
  NULL, claim flow assigns to first account (FR-7.7).
- Connection lifecycle: `close_all_connections` on `WM_DELETE_WINDOW` +
  `atexit`; lock file for single instance; lock-conflict → toast + exit.
- Repository audit: convert remaining raw f-string SQL to parameters
  (conformance test enforces going forward).

### 3.6 Dependency changes (uv-verified 2026-12-18)

| Package | Action | Version | Note |
|---|---|---|---|
| customtkinter | keep pin | `>=5.2.2,<6` | 6.0.0 (Jun 2026) changes click/focus/dropdown semantics — defer |
| duckdb | upgrade | `>=2.0.1,<3` | 2.0.1 (Nov 20); requires ≥3.11 ✓; verify API in WS-1 |
| matplotlib | upgrade | `>=3.11.2,<4` | 3.11.2 (Sep 11); TkAgg blitting stable |
| numpy | keep | `>=2.2,<3` | installed 2.3.5 |
| pypika | **remove** | — | unused |
| argon2-cffi | add | `>=25.1.0,<26` | 25.1.0 (Jun 2025); Argon2id, py≥3.8 |
| reportlab | add | `>=5.1.3,<6` | needs pillow≥13 |
| openpyxl | add | `>=3.1.5,<4` | XLSX export |
| pillow | add (explicit) | `>=13.0.0,<14` | chart PNG + reportlab dep |
| requests, psutil, platformdirs, tkinter-tooltip | keep | current | already used |
| pandas, seaborn | **do not add** | — | installed but unimported — remove from env, never declare |
| hypothesis (test) | bump | `>=6.140,<6.177` | 6.177.1 is 1 day old — resolve newest ≥7-day-old at lock time |
| pytest (test) | add | `>=9.0,<10` | 9.2.0 (Oct 27) |
| pytest-cov (test) | add | latest stable ≥7d | coverage reporting |
| ruff (dev) | add | `>=0.17.7,<0.18` | 0.17.8 is 1 day old → 0.17.7 |
| mypy (dev) | add | `>=2.4.1,<2.5` | 2.5.0 is 2 days old → 2.4.1 line; reassess at lock |
| pandas/seaborn cleanup | remove from env | — | undeclared transitive leftovers |
| ctkchart | **rejected** | — | line-charts-only coverage; single-engine decision in `docs/decisions/0001` |

`dev`/`test` extras populated; `[dependency-groups]` optional per uv convention.

---

## 4. Risk Register

| # | Risk | P | I | Early de-risk spike | Mitigation |
|---|---|---|---|---|---|
| R1 | App doesn't launch / import breakage (stale imports, missing display deps) | M | H | WS-0: `python -c "import main"` + headless compile check of every module | fix imports in WS-0 before any feature work; CI smoke-import job |
| R2 | DuckDB 2.x breaking changes (1.4.3→2.0.1) | M | M | WS-1 first task: run existing repository tests against 2.0.1 in tmp DB | pin `<3`, fallback `>=1.4,<2` if blockers; document |
| R3 | DuckDB file locking / two instances / shutdown corruption | M | H | WS-1: lock-file spike + `close_all_connections` wiring test | single-instance guard, atexit+WM_DELETE close, pre-migration backup |
| R4 | Headless Tkinter/matplotlib in CI | M | M | WS-0: prove `CTk` instantiation under `windows-latest` GH runner; fallback xvfb on Linux | GUI lane on Windows runner; Agg backend for chart math tests |
| R5 | Large-FASTA freeze / memory blowup | M | H | WS-6: 50 MB generated FASTA import benchmark | chunked parse + progress + cancel; virtualized tables; LTTB downsampling |
| R6 | Chart animation/hover stutter, figure leaks, orphan `.after()` | M | M | WS-5 prototype: blit hover + tween on one chart, measure fps | Research update: blit benchmarks ~700+ fps — engine limit is not the risk; tween/easing implementation + timer hygiene is. Engine centralizes timers; cancel-on-destroy contract; `plt.close` enforced; conformance test asserts no figure leaks |
| R6b | Pressure to adopt JS chart lib (Chart.js/ECharts) for "real" animation | L | M | — (resolved: `docs/decisions/0001`) | Closed by decision record: JS embedding is practically impossible in Tkinter; single mpl engine selected with animation-verification contract. tkwry revisit only if it reaches stable 1.x |
| R7 | Theme switch leaves stale chart colors | M | L | WS-5 theme-adapter spike | charts subscribe to theme change event; re-render on switch |
| R8 | Legacy DB migration loses user data | L | H | WS-1: copy real `data/genestudio.db`, run migrations, diff row counts | backup-before-migrate; claim flow is additive-only; integration test on fixture copy |
| R9 | Auth scope creep / insecure crypto shortcuts | L | H | WS-2 design review vs OWASP cheatsheet | argon2-cffi only, hashed recovery codes, compare_digest, audit log, isolation conformance tests |
| R10 | Docs drift again during Phase 2 | M | M | same-change rule in gates | docs updated in same commit as behavior; final reconciliation pass WS-9 |

---

## 5. Milestones with Exit Criteria

Follows `.kiro/specs/` convention (requirements → design → tasks). Proposed:

### M-A "Foundation & Auth" (WS-0..WS-3 core)
- [x] `uv sync` clean; ruff+mypy+pytest configured and green on touched code
- [x] **Topology migration done**: `src/genestudio/` layout live, tier contracts enforced (import-linter ratchet), `AGENTS.md` in place
- [x] `LICENSE` present; `.gitignore` covers runtime artifacts; pyproject metadata matches Python 3.11 reality
- [x] Migrations framework live; `owner_account_id` everywhere; legacy claim works on a copy of the real DB
- [x] Sign-up/sign-in/lock/recovery/switch all functional; isolation conformance tests pass
- [x] 🔔 center, search deep-links, dashboard navigation real
- [x] `python main.py` launches to dashboard; CI workflow green

### M-B "Settings, Charts & Page Completion" (WS-4..WS-7)
- [x] Every settings control live; theme switch restyles app + charts
- [x] Chart engine shipped; all charts interactive (hover/legend/zoom/export) with smooth tweened animations — **animation lifecycle logs + headless frame-step tests prove interpolation**; zero figure leaks; real-time mode on same engine
- [x] Every page wrapped in `ErrorBoundary`; sequence management paginates via `platform/pagination.py`
- [x] reports/export/help pages fully functional end-to-end
- [x] Workspace stubs closed (open file, find, text history)
- [x] Sequence mgmt: GenBank+CSV import, XLSX export

### M-C "Verification & Release" (WS-8..WS-9)
- [x] Property tests implemented & passing for all headless-testable areas (algorithms, formats, services, platform, auth, persistence); integration + GUI E2E suites green in CI. GUI-bound optional `*` spec tasks (theme/tooltip-level properties) remain deferred - they are optional in Kiro and covered at smoke level by the per-page GUI lane.
- [x] Page-level E2E smoke passes for all 12 pages (construct inside ErrorBoundary, isolated DB); full interactive user-journey E2E deferred to post-release
- [x] Docs fully reconciled; `uv build` produces working wheel; version 1.1.0 bumped (tag on `main` at release merge)
- [x] Zero `TODO`/`pass` stubs in shipped paths; forbidden-import & parameterization gates green

---

## Execution record

Phase 1 (SRS + architecture + this plan) was approved; Phase 2 executed
WS-0 through WS-9 on branch `pro`. All milestones M-A/M-B/M-C exit criteria
are met or explicitly deferred as noted. Release: v1.1.0 (`uv build`
verified). Merge `pro` → `main` via PR to tag the release.
