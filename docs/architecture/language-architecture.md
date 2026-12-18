# Language Architecture — GeneStudio Pro

**Runtime:** CPython 3.11 (`.python-version` = `3.11`, `requires-python = ">=3.11"`).
Toolchain: `uv` for env/lock/build; `ruff` lint+format; `mypy` typecheck.

## Conventions

- `snake_case` modules/functions, `PascalCase` classes, `*_page.py` /
  `*_viewmodel.py` / `*_service.py` / `*_repository.py` suffixes (existing law).
- Absolute imports from project root; no deep relative imports.
- Standard-library-first; new dependencies require justification in the plan.
- `pathlib.Path` for all filesystem work; `encoding="utf-8"` on text I/O.
- Dataclasses (`frozen=True, slots=True`) for domain values; `Enum`/`StrEnum`
  for closed sets; `Protocol` over ABC for swappable boundaries (per `/pythonic`).
- No PEP 695 generics (`class X[T]`, `type Alias`) — Python 3.11 ceiling; use
  `Generic[T]` and `TypeAlias`.
- Algorithms in `algorithms/` stay pure functions with docstrings — educational
  readability is a project value; no I/O, no logging side effects inside them.

## Typing contract (see `/typing` tiers adoption)

- Three tiers live in `types/`: primitives (raw-type owners), brands (one
  creation point each), shapes (frozen records / tagged unions).
- Boundary validation happens exactly once at: file parsers, dialogs, DB
  row→model mapping, settings JSON, auth inputs.
- `mypy` config: `disallow_untyped_defs`, `disallow_incomplete_defs`,
  `warn_return_any`, `strict_equality`, `no_implicit_optional`; per-module
  overrides only with a comment justifying legacy code.

## Resource & concurrency rules

- Long work → `src/genestudio/platform/async_executor.py` worker threads; UI marshal via
  `after(0, ...)`; never block the Tk loop > 100 ms.
- `with` / `ExitStack` for connections, files, figures; `contextlib.suppress`
  for intentional ignores; `raise ... from exc` when translating errors.
- No mutable/dynamic defaults; labels-not-boxes semantics; guard clauses over
  nesting; comprehensions ≤ 2 clauses.

## Version pins (uv-verified, see ENGINEERING_PLAN §3)

customtkinter `>=5.2.2,<6` · duckdb `>=2.0.1,<3` · matplotlib `>=3.11.2,<4` ·
numpy `>=2.2` · hypothesis `>=6.140` · pytest `>=9` · ruff `>=0.17.7` ·
mypy `>=2.4.1,<2.5` · argon2-cffi `>=25.1` · reportlab `>=5.1` ·
openpyxl `>=3.1.5` · pillow `>=13` · requests/psutil/platformdirs current.
