# GeneStudio Pro - Project Structure & Organization

> **Reconciliation note (WS-9):** `docs/` is the canonical documentation root
> (`docs/SRS.md`, `docs/architecture/`, `docs/ENGINEERING_PLAN.md`). Where this
> steering file disagrees with `docs/`, `docs/` wins. The codebase now lives
> under `src/genestudio/` in tiered packages - see
> `docs/architecture/topology.md` for the authoritative layout.

## Directory Structure (current, post WS-0 migration)

```
GeneStudio/
├── src/genestudio/          # installable package (uv build)
│   ├── algorithms/          # pure compute leaf - no I/O
│   │   ├── fasta_reader.py
│   │   ├── sequence_ops.py  # GC%, reverse, complement, revcomp
│   │   ├── translation.py   # DNA -> amino acids
│   │   ├── boyer_moore.py
│   │   ├── suffix_array.py
│   │   ├── approximate_match.py  # Hamming + edit distance
│   │   ├── overlap_graph.py
│   │   └── sequence_formats.py   # GenBank/CSV parse + GenBank export
│   ├── auth/                # crypto quarantine: argon2, lockout,
│   │                        #   recovery codes, audit log
│   ├── domain/              # vocabulary leaf: entities, branded types,
│   │                        #   errors, validators, SessionContext-adjacent models
│   ├── persistence/         # DuckDB + migrations + repositories
│   │   ├── db_manager.py    # connection pool, migrations, backup
│   │   ├── migrations/      # versioned schema migrations
│   │   └── repositories/    # account-scoped CRUD per domain table
│   ├── services/            # business workflows + facades
│   │   ├── account_service.py, session.py
│   │   ├── project/sequence/analysis/settings services
│   │   ├── report_service.py, export_service.py
│   │   ├── notification_service.py, search_service.py,
│   │   │   search_engine.py (FTS5), algorithm_service.py (facade)
│   │   └── network_handler.py
│   ├── types/               # primitives, brands, shapes
│   ├── platform/            # zero-domain substrate: logger, async executor,
│   │                        #   cache manager, pagination, resource manager,
│   │                        #   platform dirs, single-instance lock,
│   │                        #   text history
│   ├── config/              # package data: default_settings.json, themes
│   ├── ui/                  # CustomTkinter shell (MVVM)
│   │   ├── shell/           # main_window, navigation, page_manager
│   │   ├── pages/           # 12 pages
│   │   ├── components/      # widgets + chart_engine/ (animated charts)
│   │   ├── viewmodels/      # one VM per page + base
│   │   ├── theme_manager.py, window_state_manager.py
│   ├── main.py, __main__.py # entry point
│
├── tests/                   # pytest lanes
│   ├── conftest.py, fixtures.py, integration_tester.py (harness)
│   └── test_*.py            # unit / property / integration / gui
├── docs/                    # canonical documentation
│   ├── SRS.md, ENGINEERING_PLAN.md
│   ├── architecture/        # 10 pillar specs + topology.md
│   ├── decisions/           # ADRs (0001 chart engine, ...)
│   ├── algorithms/          # VERIFICATION.md audit record
│   └── archive/             # superseded docs
├── .kiro/                   # specs + steering (steering = secondary to docs/)
├── .github/workflows/ci.yml
├── pyproject.toml           # uv project, ruff, mypy, import-linter
└── AGENTS.md                # agent rulebook + tier contracts
```

## Tier rules (summary - full contract in topology.md)

- `algorithms`, `domain`, `types`, `platform` are leaves - no upward imports
- `views`/`ui` never import `duckdb` or repositories directly
- `persistence` never reaches upward; takes `account_id` parameters only
- `services` orchestrate repositories + algorithms via facades
- Legacy root dirs (`gui/`, `models/`, `utils/`, `views/`, `repositories/`,
  `database/`) were dissolved in WS-0 - do not recreate them.
