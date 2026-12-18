# Project Topology ADR: GeneStudio Pro

- **Status:** Proposed (pending Phase 1 approval)
- **Mode:** Brownfield Migration
- **Primary Stack:** Python 3.11 · CustomTkinter · DuckDB · Matplotlib · uv
- **Method:** `topology` skill — Zero-Assumption Protocol, 7 Discovery Gates

---

## 1. Product Ontology Card

- **What this product fundamentally is:** A single-user, local-first desktop
  workbench where a bioinformatics student/researcher imports sequences,
  runs educational algorithm pipelines, explores results in interactive
  charts, and produces reports — with strict per-account data isolation on a
  shared machine.
- **Dominant structural tensions:**
  - **Invariant Core (educational purity):** `algorithms/` is the product's
    reason to exist — pure, readable, I/O-free computation. Any tier that
    lets UI or SQL leak into it destroys the core value.
  - **Blast-radius & churn asymmetry:** Volatile seams (DuckDB engine,
    matplotlib, argon2-cffi, GitHub update check, reportlab/openpyxl) evolve
    on different clocks than domain workflows; auth/crypto is a security
    boundary that must be quarantined, not sprinkled through services.
  - **Wide-shallow CRUD scale:** 12 pages × uniform list/edit/run/report
    lifecycles — favors clean layered boundaries over exotic tiers.
- **Why this exact tier count (Minimality Proof):** Seven depth-1 tiers, each
  answering a binary placement question no sibling can answer. Merging
  `domain/` into `services/` would let entities import workflows; merging
  `auth/` into `services/` would put Argon2/recovery code next to report
  generators; merging `platform/` into anything re-creates the `utils/`
  junk drawer that already leaked `search_engine` (domain logic) and dead
  themed-components into "utilities". Fewer tiers break these invariants.
- **Rejected stereotypes & borrowed patterns:**
  - `features/` vertical slices — pages share services/repos; slicing by
    page would duplicate the persistence tier per feature.
  - `apps/`+`packages/` monorepo wrapper — `[OBSERVED]` single runnable
    target (`main.py`); no workspace manifests.
  - Clean/Hexagonal `domain/application/infrastructure/presentation` —
    horizontal split that hides this product's real tensions (pure compute
    core, crypto quarantine, volatile persistence seam).
  - Borrowed `runtime/`/`capabilities/`/`connectors/` tiers — no live
    autonomous process, no multi-binary ownership uncertainty, no volatile
    connector fleet. Marked N/A, not invented.
  - Keeping `utils/` — proven junk drawer (14 modules, mixed purity).

---

## 2. Evidence & Assumption Ledger

| Dimension | Fact / Decision | Status | Source / Evidence |
|---|---|---|---|
| Runnable targets | Single desktop app, entry `main.py` | `[OBSERVED]` | repo root, `pyproject.toml` |
| Execution & time model | Request-driven CRUD + worker-thread async for heavy ops; no autonomous live process | `[OBSERVED]` | `utils/async_executor.py`, services |
| Concurrency & authority | Single-actor sequential sessions; multi-*account* isolation is a data-scoping concern, not live contention | `[USER-CONFIRMED]`-equivalent | SRS FR-7; local-only auth mandate |
| Cross-tier freshness | Standard typed contracts (domain models, account_id params); no mid-flight authority bus needed | `[OBSERVED]` | no WebSocket/queue/CRDT deps in `pyproject.toml` |
| Team & blast-radius | Solo/small team; junior isolation via tier contracts + CI gates, not physical lane splits | `[USER-CONFIRMED]` | mandate "solo/small-team scale" |
| Second binary/CLI planned | None declared | `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` | if a CLI/headless target appears, `algorithms/`+`domain/`+`services/` already compose without `ui/` — topology absorbs it without restructure |
| Packaging layout | `src/genestudio/` single-package layout | `[USER-CONFIRMED]`-equivalent | professional Python standard; current flat packages + broken `force-include` motivate it; cheapest moment is WS-0 before new code lands |

---

## 3. Tier Contract Matrix

Depth-1 = immediate children of `src/genestudio/` (plus repo-root support
dirs). One binary Yes/No question per tier.

| Tier | Single Defining Question | Allowed Knowledge | Constitutional Prohibitions | Allowed Outbound Deps |
|---|---|---|---|---|
| `algorithms/` | "Is this a pure computation over sequence/graph/text data with zero I/O?" | Math, string/graph algorithms, the 8 educational bio modules | No imports of `ui`, `services`, `persistence`, `auth`, `platform`, `duckdb`, `customtkinter`; no file/network/DB access; no mutation of inputs. (Note: `services/search_engine.py` does SQLite FTS I/O, so it correctly lives in `services/`, not here.) | `domain` (branded types only), `types` |
| `domain/` | "Does this name, brand, validate, or carry a GeneStudio concept (entity, ID, error, session fact)?" | Entities, `NewType`/`Annotated` brands, error hierarchy, `SessionContext`, validators, enums | No I/O, no widgets, no SQL, no algorithm imports, no service imports — leaf vocabulary tier | none (leaf) |
| `auth/` | "Does this enforce authentication, credential, recovery, lockout, or security-audit rules?" | Argon2id hasher seam, recovery codes, lockout/backoff policy, auth audit writer | No plaintext password handling outside hasher; no UI imports; no business workflows (account CRUD lives in `services/`) | `domain`, `platform`, `persistence` (audit/recovery repos) |
| `persistence/` | "Does this touch DuckDB, own schema/migrations, or translate rows↔models?" | `DatabaseManager`, repositories, `migrations/`, backup/snapshot | No business rules, no widgets, no auth/session reads — `account_id` arrives as a parameter only; 100% parameterized SQL | `domain`, `platform` |
| `services/` | "Does this orchestrate a user-facing business workflow across algorithms+data?" | Analysis, search, projects, sequences, reports, export, settings, notifications, update check, account service, file importers | No widgets, no SQL, no `duckdb` imports; never reads session context directly — receives `account_id`/principal from caller | `domain`, `algorithms`, `auth`, `persistence`, `platform` |
| `ui/` | "Does this render CustomTkinter widgets or hold presentation state?" | `shell/` (window, header, sidebar, footer, PageManager), `pages/`, `components/` (UX kit, `charts/` engine), `viewmodels/` | No `duckdb`, `repositories`, `persistence`, `database` imports (CI-enforced); no SQL; VMs call services only | `domain` (types only), `services`, `platform` (logger/tooling utils) |
| `platform/` | "Could this module be open-sourced to an unrelated app unchanged?" | Logger, async executor, formatting, network handler, platformdirs, cache, pagination, resource manager | Zero GeneStudio nouns (no `Sequence`, `Project`, `Account`); no upper-tier imports — pure substrate | none (leaf, internal acyclic DAG) |

Repo-root (not package tiers): `tests/` (mirrors package), `docs/`,
`.kiro/` (specs+steering), `scripts/` (dev tools: integration tester),
`data/`+`logs/` (runtime, gitignored), `config/` shipped defaults **inside**
`src/genestudio/config/` as package data.

---

## 4. Annotated Root ASCII Tree (Depth 1-2)

```text
GeneStudio/
├── src/genestudio/               # single distributable package
│   ├── main.py                   # thin entry: bootstrap → App.run()
│   ├── algorithms/               # PURE compute: 8 bio modules + search/pattern cores
│   ├── domain/                   # vocabulary leaf: entities, brands, errors, SessionContext
│   ├── auth/                     # crypto/security quarantine: hasher, recovery, lockout, audit
│   ├── persistence/              # DuckDB seam: db_manager, repositories/, migrations/
│   ├── services/                 # business workflows: analysis, reports, export, settings…
│   ├── ui/                       # ALL presentation (MVVM)
│   │   ├── shell/                #   MainWindowPro, PageManager, header, sidebar, footer
│   │   ├── pages/                #   12 pages + auth/account/notification screens
│   │   ├── components/           #   UX kit + charts/ engine + editor support
│   │   └── viewmodels/           #   presentation state (no widgets, no SQL)
│   ├── platform/                 # zero-domain substrate: logger, async, network, dirs, cache
│   └── config/                   # package data: default_settings.json, themes/*.json
├── tests/                        # unit/ property/ integration/ e2e/ fixtures/
├── docs/                         # SRS.md, ENGINEERING_PLAN.md, architecture/, decisions/
├── .kiro/                        # specs + steering (existing governance — reconciled in WS-9)
├── scripts/                      # dev tools (integration_tester etc.)
├── pyproject.toml  uv.lock  .python-version  README.md  LICENSE  AGENTS.md
└── data/  logs/                  # runtime artifacts — gitignored
```

---

## 5. Hidden Seams & Cross-Tier Contracts

### 5.1 Cross-Tier Contracts

- **Contract location:** `domain/` — entities, branded IDs, `SessionContext`,
  error types are the only legal payloads crossing tier boundaries.
- **Account scoping:** repositories receive `account_id` as an explicit
  parameter; `SessionContext` (domain) is read only by `services/` and `ui/`
  viewmodels — never by `persistence/` or `algorithms/`.
- **No live authority bus:** single-actor app; settings/theme changes
  propagate via `theme_manager` observer inside `ui/` — N/A for a bus.

### 5.2 Static-to-Live Lifecycle Handoff — N/A

No autonomous live process; heavy work runs on worker threads marshaled via
`after(0)` — a threading concern inside `platform/async_executor`, not a
tier seam.

### 5.3 Vendor Seam Containment

| Volatile seam | Contained at | Swap surface |
|---|---|---|
| DuckDB | `persistence/db_manager.py` | one file + migrations |
| Argon2id | `auth/hasher.py` (`PasswordHasher` Protocol) | one file |
| Matplotlib | `ui/components/charts/` engine | engine internals only |
| Update check (GitHub) | `services/update_service.py` → `UpdateProvider` | one file |
| Report/Excel/PDF writers | `services/export_service.py`, `report_service.py` writer Protocols | one file per format |

---

## 6. Concurrency & Authority Model

**N/A — single-actor workflow with no concurrent live contention.** Accounts
are sequential sessions on one machine; the only shared-state risk is the
DuckDB single-writer file, handled by the single-instance lock + connection
lifecycle in `persistence/` (WS-1), not by an arbitration tier.

---

## 7. Adversarial Stress-Test Report

| # | Test | Probe & Impact | Adjustment | Verdict |
|---|---|---|---|---|
| 1 | **Test 10 — Anti-Anchoring** | Every tier name derived from product reality (`algorithms`, `domain`, `auth`, `persistence`, `services`, `ui`, `platform`); no `features/`, `apps/`, `runtime/`, `capabilities/` borrowed; each tier passes rent test | none | Pass |
| 2 | **Test 9 — 5-Second Placement** | "New FASTA parser?" → `services/` (workflow) not `persistence/`; "New GC% algorithm?" → `algorithms/`; "New chart type?" → `ui/components/charts/`; "New settings key?" → `domain/`+`services/settings` | none | Pass |
| 3 | **Test 5 — Hidden First-Class Citizen** | Is auth buried? No — promoted to depth-1 `auth/` (defining differentiator of v1, security quarantine). Is chart engine buried? No — `ui/components/charts/` is a named subsystem, not scattered page code | none | Pass |
| 4 | **Test 6 — Zero-Domain Leakage** | `platform/` audited: `search_engine.py` (domain logic) → moves to `algorithms/`; `validators.py` (sequence rules) → `domain/`; `themed_components`/`font_settings_panel` (UI) → `ui/` or deleted; `integration_tester` → `scripts/` | membership rules fixed in §3 | Pass |
| 5 | **Test 1 — Second Consumer Shift** | If a CLI/headless target appears, it composes `algorithms`+`domain`+`services`+`persistence` without `ui/` — no restructure needed | none | Pass |

---

## 8. Enforcement Blueprint

### 8.1 Dependency Direction Matrix

| From \ To | `algorithms/` | `domain/` | `auth/` | `persistence/` | `services/` | `ui/` | `platform/` |
|---|---|---|---|---|---|---|---|
| `algorithms/` | Internal | Allowed | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden |
| `domain/` | Forbidden | Internal | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden |
| `auth/` | Forbidden | Allowed | Internal | Allowed | Forbidden | Forbidden | Allowed |
| `persistence/` | Forbidden | Allowed | Forbidden | Internal | Forbidden | Forbidden | Allowed |
| `services/` | Allowed | Allowed | Allowed | Allowed | Internal | Forbidden | Allowed |
| `ui/` | Forbidden | Allowed (types) | Forbidden | Forbidden | Allowed | Internal | Allowed |
| `platform/` | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Internal DAG |

### 8.2 `AGENTS.md` governance snippet

Shipped as root `AGENTS.md` — tier questions, prohibitions, boundary rules,
and the "stop on placement ambiguity" clause. (See repo root.)

### 8.3 Static boundary check

- **Tool:** `import-linter` (dev dependency) with `forbidden` + `layers`
  contracts in `pyproject.toml`, `root_package = "genestudio"`.
- **Contracts:**
  - `algorithms` forbidden → `ui, services, persistence, auth, platform`
  - `domain` forbidden → all other genestudio tiers
  - `platform` forbidden → all other genestudio tiers
  - `persistence` forbidden → `services, ui, auth`-internals beyond repos,
    `algorithms`, `platform` allowed
  - `ui` forbidden → `persistence, algorithms, auth` (+ `duckdb` direct)
  - layers contract: `platform < domain < {algorithms, auth, persistence} < services < ui`
- **Fallback/augment:** `tests/architecture/test_import_boundaries.py` —
  AST scan asserting the same matrix (runs without import-linter install).

---

## 9. Brownfield Strangler-Fig Migration Plan

Executed inside **WS-0** (cheapest moment — before new feature code lands):

1. **Phase 1 — Freeze:** land this ADR + `AGENTS.md` + import-boundary test
   in baseline/ratchet mode (existing flat layout grandfathered).
2. **Phase 2 — Package-ize:** create `src/genestudio/`; `git mv` the eight
   existing packages under it; mechanical import rewrite
   (`from views.` → `from genestudio.ui.` etc.); fix `pyproject.toml` to
   hatchling/setuptools src-layout; `main.py` → `genestudio/main.py` +
   console script; verify `uv sync` + full test suite green.
3. **Phase 3 — Tier renames (one commit each, keep green):**
   `views/`→`ui/` (absorbing `viewmodels/` → `ui/viewmodels/`),
   `models/`→`domain/` (+`types/`+errors+session), `repositories/`+
   `database/`→`persistence/`, `utils/`→`platform/` (purged per §7-Test-6),
   new `auth/` + `services/` additions.
4. **Phase 4 — Drain:** move misplaced modules per §7-Test-6 list;
   delete dead chain (`themed_components`/`font_settings_panel` or wire);
   violation baseline → 0.
5. **Phase 5 — Strict:** flip import-linter/contracts from ratchet to
   zero-violation; delete legacy root packages.

Each phase is independently shippable; builds stay green throughout.
