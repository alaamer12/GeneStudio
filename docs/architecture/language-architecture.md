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

- Three tiers live in `src/genestudio/types/`: primitives (raw-type owners),
  brands (one creation point each), shapes (frozen records).
- Boundary validation happens exactly once at: file parsers, dialogs, DB
  row→model mapping (`*.from_dict` is the creation point for entity ids),
  settings JSON, auth inputs.
- `mypy` config: `disallow_untyped_defs`, `disallow_incomplete_defs`,
  `warn_return_any`, `strict_equality`, `no_implicit_optional`; per-module
  overrides only with a comment justifying legacy code.

### Type catalog

| Type | Tier | Built from | Creation point | Policy | Users |
|------|------|-----------|----------------|--------|-------|
| `SequenceContent` | 1 | `str` | n/a (alias) | any | sequence models, parsers |
| `QualityScore` | 1 | `float` | n/a (alias) | any | analysis results |
| `AccountName` | 1 | `str` | `parse_account_name` | normalize-then-reject | auth |
| `JsonObject` | 1 | `dict[str, Any]` | n/a (alias) | any | parameters/results/metadata fields |
| `AccountId` | 2 | `int` | `make_account_id` | reject non-positive | Account, session, repos, services, audit |
| `ProjectId` | 2 | `int` | `make_project_id` | reject non-positive | Project, Sequence, Analysis, services |
| `SequenceId` | 2 | `int` | `make_sequence_id` | reject non-positive | Sequence, Analysis, services |
| `AnalysisId` | 2 | `int` | `make_analysis_id` | reject non-positive | Analysis, services |
| `ValidatedSequence` | 2 | `str` | charset validators in `Sequence.validate` | reject invalid IUPAC | sequence pipeline |
| `AccountShape`/`SequenceShape` | 3 | brands | row mappers | n/a | persistence boundary |

Notes: `settings.account_id = 0` is a **scope sentinel** (global), not an
entity reference — intentionally left `int`. Report/export/notification rows
are `dict`-shaped and carry raw `int` ids (no domain model exists for them).
`BaseRepository[T, I]` and `BaseService[T, I]` are generic over the id brand,
so `get_by_id`/`delete`/`exists` are brand-checked per repository.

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
