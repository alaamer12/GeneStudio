<div align="center">

# GeneStudio Pro

**A local-first desktop workbench for DNA sequence analysis** — classical
string-matching algorithms, everyday sequence operations, and bioinformatics
visualization in one private, offline-capable application.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()

[Features](#features) · [Tour](#tour) · [Documentation](#documentation) · [Development](#development)

</div>

---

## What it is

GeneStudio Pro brings sequence analysis tools that usually live in a terminal
or a web service onto your own machine. It pairs rigorous classical algorithms
— Boyer-Moore, KMP, suffix arrays, edit distance — with the daily operations
researchers actually perform: importing FASTA/GenBank/CSV, computing GC
content, translating CDS regions, searching for motifs, building overlap
graphs, charting results, and generating reports.

Everything runs locally against an embedded DuckDB database. Local accounts
with Argon2id password hashing isolate each user's projects, sequences, and
analyses; there is no account server, no telemetry, and no cloud dependency —
the only network call in the codebase is an optional update check.

GeneStudio is built for molecular-biology students, researchers, and
bioinformaticians who want a fast, private, script-free analysis environment.

---

## Features

### Sequence analysis

- **Import** FASTA, GenBank, and CSV; **export** to FASTA, GenBank, CSV, JSON,
  or XLSX with batch operations and full history.
- **Operations**: GC% calculation, reverse, complement, reverse-complement,
  and DNA→protein translation with a built-in codon table.
- **Workspace editor**: scrollable sequence viewer with in-editor find,
  undo/redo history, and per-sequence actions.

### Pattern matching

- **Exact matching**: Boyer-Moore (bad-character and good-suffix rules), KMP,
  naive search, and suffix-array search.
- **Approximate matching**: Hamming distance, edit distance (dynamic
  programming), and threshold-based approximate matching.
- **Overlap graphs**: construct and explore overlap graphs over sequence sets.
- Match positions are highlighted in the results view; results export in
  multiple formats.

### Projects, accounts, and persistence

- Local account system: Argon2id hashing, lockout, recovery codes, audit log,
  session lock, and per-account data isolation on every domain table.
- DuckDB persistence with versioned migrations and pre-migration
  `EXPORT DATABASE` backups; single-instance lock; window state restored
  between sessions.

### Visualization

- Animated chart engine (matplotlib + TkAgg blitting, tween scheduler, hover
  crosshair, clamped tooltips, legend toggle, zoom/pan, PNG/SVG/PDF export).
- 2D line/bar/scatter/heatmap plots, pie and donut charts, and 3D
  visualizations fed by sequence, analysis, or project data.

### Reports, notifications, and shell

- Report generation (HTML / PDF / Markdown) from templates over live data.
- Notification center, global search with deep-links into pages, and a
  persistent status footer.
- Dark/light/system themes, color schemes, font scaling, reduced-motion
  support, and per-account persisted settings.
- Async execution for heavy work; resource monitoring and streaming for large
  files.

---

## Tour

Screenshots captured from a running instance with demo data (dark theme unless
noted).

### Workspace

| | |
|---|---|
| **Dashboard** — project stats, recent activity, quick actions<br><img src="docs/assets/screenshots/00-dashboard.png" width="420"> | **Projects** — create, organize, and manage analysis projects<br><img src="docs/assets/screenshots/01-projects.png" width="420"> |
| **Workspace** — sequence editor with viewer, find, and history<br><img src="docs/assets/screenshots/02-workspace.png" width="420"> | **Sequence Management** — tabular sequences with batch operations<br><img src="docs/assets/screenshots/03-sequence_management.png" width="420"> |

### Analysis

| | |
|---|---|
| **Analysis** — pick a type, configure parameters, run<br><img src="docs/assets/screenshots/04-analysis.png" width="420"> | **Pattern Matching** — algorithm selection and thresholds<br><img src="docs/assets/screenshots/05-pattern_matching.png" width="420"> |
| **Pattern results** — highlighted matches and positions<br><img src="docs/assets/screenshots/14-pattern_results.png" width="420"> | **Analysis results** — completed run output<br><img src="docs/assets/screenshots/22-analysis_results.png" width="420"> |

### Visualization and graphs

| | |
|---|---|
| **Visualization** — interactive plots from live data<br><img src="docs/assets/screenshots/06-visualization.png" width="420"> | **Line chart** — GC content plotted from a real sequence<br><img src="docs/assets/screenshots/23-viz_line_chart.png" width="420"> |
| **Graph Analysis** — overlap-graph exploration<br><img src="docs/assets/screenshots/07-graph_analysis.png" width="420"> | **Reports** — generated quality report from live data<br><img src="docs/assets/screenshots/21-reports_generated.png" width="420"> |

### Data and output

| | |
|---|---|
| **Reports** — template-driven report generation<br><img src="docs/assets/screenshots/08-reports.png" width="420"> | **Export** — batch export with format options and history<br><img src="docs/assets/screenshots/09-export.png" width="420"> |
| **Sequence metadata editor**<br><img src="docs/assets/screenshots/20-dlg_metadata_edit.png" width="420"> | **Batch tag dialog**<br><img src="docs/assets/screenshots/18-dlg_batch_tag.png" width="420"> |

### Shell and settings

| | |
|---|---|
| **Settings** — appearance, preferences, advanced tabs<br><img src="docs/assets/screenshots/10-settings.png" width="420"> | **Preferences tab**<br><img src="docs/assets/screenshots/15-settings_preferences.png" width="420"> |
| **Notification center**<br><img src="docs/assets/screenshots/12-notifications.png" width="420"> | **Account menu**<br><img src="docs/assets/screenshots/13-profile_menu.png" width="420"> |
| **Global search** — deep-links into pages<br><img src="docs/assets/screenshots/24-search_results.png" width="420"> | **Sign-in dialog**<br><img src="docs/assets/screenshots/25-dlg_sign_in.png" width="420"> |
| **Help** — contextual documentation<br><img src="docs/assets/screenshots/11-help.png" width="420"> | **Dashboard — light theme**<br><img src="docs/assets/screenshots/26-dashboard_light.png" width="420"> |

Additional captures (project creation, batch export, advanced settings) are in
[`docs/assets/screenshots/`](docs/assets/screenshots/).

---

## Documentation

| Document | Contents |
|---|---|
| [INSTALL.md](INSTALL.md) | Prerequisites, install, first run, verification, packaging, troubleshooting |
| [USAGE.md](USAGE.md) | Page-by-page guide, core workflows, data locations, formats |
| [docs/SRS.md](docs/SRS.md) | Software requirements specification |
| [docs/architecture/](docs/architecture/) | Topology, database, UI, error, display, and testing pillar specs |
| [docs/algorithms/VERIFICATION.md](docs/algorithms/VERIFICATION.md) | Algorithm correctness audits and permanent property tests |
| [docs/decisions/](docs/decisions/) | Architecture decision records |
| [AGENTS.md](AGENTS.md) | Agent rulebook and tier contracts |

## Development

```bash
uv sync --extra dev --extra test
uv run pytest -m "not gui" -q   # unit + property + integration
uv run pytest -m gui -q         # GUI smoke lane (needs a display)
uv run ruff check src tests scripts
uv run lint-imports             # tier boundary contracts
```

The codebase is organized into enforced tiers — `algorithms/` (pure compute),
`domain/` (entities and branded types), `persistence/` (DuckDB + migrations),
`services/` (workflows), `platform/` (zero-domain substrate), and `ui/`
(CustomTkinter shell, pages, viewmodels) — with boundaries enforced by
`import-linter` contracts and an AST boundary test.

## License

[MIT](LICENSE) © Alaamer
