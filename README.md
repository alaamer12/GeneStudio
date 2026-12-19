# GeneStudio Pro

Local-first desktop workbench for DNA sequence analysis and bioinformatics
algorithms, built with Python 3.11, CustomTkinter, and DuckDB.

GeneStudio combines classical string-matching algorithms (Boyer-Moore,
suffix arrays, edit distance) with everyday sequence operations (GC%,
reverse/complement, translation) inside a multi-page desktop application
with local accounts, persistent projects, reports, and exports.

---

## Features

### Sequence analysis

- FASTA / GenBank / CSV import, FASTA / GenBank / CSV / JSON / XLSX export
- GC% calculation, reverse, complement, reverse-complement
- DNA → amino-acid translation with a built-in codon table
- Scrollable sequence viewer with in-editor search and undo/redo history

### Pattern matching

- Exact matching: Boyer-Moore (bad-character and good-suffix rules),
  KMP, naive search, suffix-array search
- Approximate matching: Hamming distance, edit distance (dynamic
  programming), threshold-based approximate matching
- Overlap-graph construction from sequence sets
- All match positions highlighted in the results view

### Projects, accounts, and persistence

- Local account system (Argon2id password hashing, lockout, recovery
  codes, audit log, session lock)
- Per-account data isolation on every domain table
- DuckDB persistence with versioned migrations and pre-migration
  backups (`EXPORT DATABASE`)
- Single-instance lock; window state restored between sessions

### Visualization

- Animated chart engine (matplotlib + TkAgg blitting, tween scheduler,
  hover crosshair, clamped tooltip, legend toggle, zoom/pan,
  PNG/SVG/PDF export)
- 2D plots, pie/donut charts, heatmaps, and 3D visualizations

### Reports, exports, and help

- Report generation (HTML / PDF / Markdown) from built-in templates
- Export history with completion notifications
- Contextual help pages and algorithm documentation

### Platform

- Dark/light themes, font scaling, reduced-motion support
- Notification center, global search with deep-links, footer status
- Async execution for heavy work; resource monitoring and streaming
  for large files

---

## Requirements

- Python 3.11
- Windows, macOS, or Linux (developed on Windows)

---

## Installation

This project uses [uv](https://docs.astral.sh/uv/) as its only package
manager.

```bash
git clone <repo-url>
cd GeneStudio
uv sync --extra dev
```

For a packaged build:

```bash
uv build
```

---

## Running

```bash
uv run python -m genestudio
```

The first launch creates the application database under the platform
user-data directory (via `platformdirs`) and runs all migrations.

---

## Testing

```bash
# Headless lanes: unit + property + integration
uv run pytest -m "not gui" -q

# GUI smoke lane (requires a display)
uv run pytest -m gui -q
```

CI (`.github/workflows/ci.yml`) runs ruff, import-linter boundary
contracts, and the headless test lane on `windows-latest`.

---

## Project structure

```
src/genestudio/
├── algorithms/    # pure compute - no I/O (sequence ops, matching, formats)
├── auth/          # Argon2 hashing, lockout, recovery codes, audit
├── domain/        # entities, branded types, errors, validators
├── persistence/   # DuckDB manager, migrations, account-scoped repositories
├── services/      # business workflows (projects, sequences, reports...)
├── types/         # shared primitives and branded types
├── platform/      # logger, async executor, cache, pagination, dirs
├── config/        # package data: default settings + themes
└── ui/            # CustomTkinter shell, pages, components, viewmodels

tests/             # unit / property / integration / gui lanes
docs/              # SRS, architecture pillars, ADRs, engineering plan
```

Tier boundaries are enforced by `import-linter` contracts and an AST
boundary test - see `docs/architecture/topology.md` and `AGENTS.md`.

---

## Documentation

- `docs/SRS.md` - software requirements specification (v1.1)
- `docs/ENGINEERING_PLAN.md` - workstreams WS-0..WS-9 and milestones
- `docs/architecture/` - topology, DB, UI, error, testing, and other
  pillar specifications
- `docs/decisions/` - architecture decision records
- `AGENTS.md` - agent rulebook and tier contracts

---

## License

MIT
