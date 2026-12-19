# Installing GeneStudio Pro

GeneStudio Pro is a local-first desktop application for DNA sequence analysis.
It runs on Windows, macOS, and Linux and stores all data locally — there is no
account server and no cloud dependency.

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11 or newer | Developed and CI-tested on 3.11; 3.12/3.13 also supported |
| [uv](https://docs.astral.sh/uv/) | latest | The project's only package manager |
| Display | any | GUI app (CustomTkinter + TkAgg); headless use is tests-only |

## Install from source

```bash
git clone https://github.com/alaamer12/GeneStudio.git
cd GeneStudio
uv sync --extra dev --extra test
```

- `--extra dev` installs the lint/type/boundary tooling (ruff, mypy,
  import-linter) used by CI.
- `--extra test` installs the test stack (pytest, pytest-cov, hypothesis).
  Omit it if you only intend to run the app.

`uv sync` creates the project `.venv` and installs all runtime dependencies:
CustomTkinter, matplotlib, NumPy, DuckDB, Argon2id hashing, ReportLab,
openpyxl, and others (see `pyproject.toml`).

## Run

```bash
uv run genestudio
```

or equivalently:

```bash
uv run python -m genestudio
```

On first launch the app:

1. Creates its data directory under the platform user-data location
   (`platformdirs`): `GeneStudio/<username>/` inside the OS user-data dir
   (`%APPDATA%\GeneStudio` on Windows, `~/Library/Application Support/GeneStudio`
   on macOS, `~/.local/share/GeneStudio` on Linux).
2. Runs all database migrations against a local DuckDB file.
3. Shows the sign-up dialog so you can create a local account.

## Verify the installation

```bash
# Application imports and version
uv run python -c "import genestudio.main; print(genestudio.main.__version__)"

# Headless test lane (requires the test extra)
uv run pytest -m "not gui" -q

# GUI smoke lane (requires a display)
uv run pytest -m gui -q
```

## Packaged build

```bash
uv build
```

produces `dist/genestudio-<version>.whl` and a matching sdist. Install the
wheel into any environment with `uv pip install dist/genestudio-*.whl`; the
`genestudio` console command becomes available.

## Upgrading

```bash
git pull
uv sync --extra dev --extra test
```

Database migrations run automatically on next launch, with a pre-migration
`EXPORT DATABASE` backup taken first.

## Uninstalling

- **Source checkout:** delete the repository and its `.venv`.
- **Wheel install:** `uv pip uninstall genestudio` (or `pip uninstall`).
- **User data:** the database, settings, logs, and window state live under the
  platform user-data directory described above — delete `GeneStudio/` there to
  remove all local data.

## Troubleshooting

- **"GeneStudio is already running"** — the app enforces a single-instance
  lock because DuckDB is single-writer. Close the other instance.
- **Database locked errors** — another process holds the DuckDB file; ensure
  no second GeneStudio instance or external DuckDB client is attached.
- **GUI fails to start on a headless machine** — expected; the GUI lane needs a
  real display. Use the headless test lane (`-m "not gui"`) for CI-style runs.
- **Stale window position off-screen** — window geometry is restored from the
  user-data directory; delete the saved state file or resize via the OS window
  controls.
