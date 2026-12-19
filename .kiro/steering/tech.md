# GeneStudio Pro - Technical Stack & Build System

> **Reconciliation note (WS-9):** `docs/` is the canonical documentation root
> (`docs/SRS.md`, `docs/architecture/`, `docs/ENGINEERING_PLAN.md`). Where this
> steering file disagrees with `docs/`, `docs/` wins. The codebase now lives
> under `src/genestudio/` in tiered packages - see
> `docs/architecture/topology.md` for the authoritative layout.

## Tech Stack

### Core Framework
- **Python 3.11** (pinned via `.python-version`; `requires-python >=3.11`)
- **CustomTkinter `>=5.2,<6`** - Modern GUI framework with dark/light themes
- **Matplotlib 3.11.x** - chart engine (`ui/components/chart_engine/`)

### Architecture Pattern
- **MVVM (Model-View-ViewModel)** - `ui/viewmodels/` + `ui/pages/`
- **Repository Pattern** - account-scoped DuckDB repositories
- **Service Layer** - business workflows in `services/`
- **Tiered topology** - enforced by import-linter + AST boundary test
  (`docs/architecture/topology.md`)

### Current Dependencies (see `pyproject.toml` for pinned versions)
```
customtkinter     # GUI
matplotlib        # charts/plots/3D
duckdb            # persistence
argon2-cffi       # password hashing (Argon2id)
reportlab         # PDF reports
openpyxl          # XLSX export
pillow            # imaging
platformdirs      # platform paths
psutil            # resource monitoring
hypothesis        # property tests (dev)
pytest            # test lanes (dev)
ruff              # lint (dev)
mypy              # typing (dev)
import-linter     # boundary contracts (dev)
```

Dropped during WS-0: **PyPika** (zero imports - repositories use
parameterized `?` SQL), **pandas/seaborn** (undeclared transitive deps,
not needed).

## Build & Run

Package manager is **uv only** - never `pip install` into the project env.

```bash
uv sync --extra dev          # install
uv run python -m genestudio  # run the app
uv run pytest -m "not gui"   # headless tests
uv run ruff check src tests  # lint
uv run lint-imports          # tier contracts
uv build                     # build wheel/sdist
```

Runtime entry point: `src/genestudio/__main__.py` → `main.py`.
Version lives in `pyproject.toml` and `src/genestudio/__init__.py` /
`main.py` `__version__` (kept in sync - SemVer, tagged `vX.Y.Z` on `main`).

## Testing

Lanes: unit / property (hypothesis) / integration / `pytest.mark.gui`
(GUI smoke, needs a display). CI runs lint + import-linter + headless
tests on `windows-latest` (`.github/workflows/ci.yml`).
