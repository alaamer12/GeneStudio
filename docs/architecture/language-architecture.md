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

- Three tiers live in `src/genestudio/types/`, one-way dependencies
  (`primitives` ← `brands` ← `shapes`; enforced by an import-linter layers
  contract):
  - `types/primitives/` — one file per raw-type family (`string`, `number`,
    `json`); the only place raw `str`/`int`/`float`/`dict` refinements are
    named. Visible-state rules only (emptiness, sign, range, finiteness).
  - `types/brands/` — one file per domain (`identity`, `sequence`, `project`,
    `analysis`, `account`, `search`, `files`, `common`); every domain meaning
    has exactly one `parse_*`/`make_*` creation point. Closed sets are
    `Literal` unions with a tuple mirror + parse function.
  - `types/shapes/` — frozen records built on primitives+brands
    (`persistence.py` row shapes).
- Boundary validation happens exactly once at: file parsers, dialogs, DB
  row→model mapping (`*.from_dict` is the creation point for entity ids and
  branded fields), settings JSON, auth inputs. Entity models delegate their
  runtime `validate()` to the same creation points.
- `mypy` config: `disallow_untyped_defs`, `disallow_incomplete_defs`,
  `warn_return_any`, `strict_equality`, `no_implicit_optional`,
  `warn_unreachable`, `disallow_any_generics`; per-module overrides only
  with a comment justifying legacy code.

### Type catalog

Tier 1 — primitives (`types/primitives/`):

| Type | Built from | Creation point | Policy | Users |
|------|-----------|----------------|--------|-------|
| `PlainString` | `str` | n/a (alias) | any | chain base, boundary input |
| `NonEmptyString` | `str` | `parse_non_empty_string` | reject blank | all text brands |
| `SequenceContent` | `str` | n/a (alias) | any | sequence pipeline |
| `IntNumber` / `FloatNumber` | `int`/`float` | n/a (alias) | any | chain bases |
| `PositiveIntNumber` | `int` | `parse_positive_int` | reject `<1`, `bool` | id checks |
| `NonNegativeIntNumber` | `int` | `parse_non_negative_int` | reject `<0`, `bool` | counts, lengths |
| `Percentage` | `float` | `parse_percentage` | reject outside `[0,100]`, non-finite | GC% |
| `NonNegativeFloatNumber` | `float` | `parse_non_negative_float` | reject `<0`, non-finite | timings |
| `QualityScore` | `float` | n/a (alias) | any | analysis results |
| `JsonObject` / `JsonList` | `dict`/`list` | n/a (alias) | any | parameters/results/metadata |

Tier 2 — brands (`types/brands/`), one creation point each:

| Type | Domain file | Built from | Creation point | Policy |
|------|------------|-----------|----------------|--------|
| `AccountId`,`SequenceId`,`ProjectId`,`AnalysisId` | `identity` | `int` | `make_*_id` | reject non-positive |
| `SequenceHeader` | `sequence` | `NonEmptyString` | `parse_sequence_header` | reject empty, >500 chars |
| `SequenceNotes`,`SequenceTag` | `sequence` | `str`/`NonEmptyString` | `parse_sequence_*` | notes free; tag non-empty |
| `SequenceType` | `sequence` | `Literal` | `parse_sequence_type` | closed set dna/rna/protein |
| `SequenceLength` | `sequence` | `NonNegativeIntNumber` | `parse_sequence_length` | >= 0 |
| `GcPercentage` | `sequence` | `Percentage` | `parse_gc_percentage` | [0,100] |
| `ValidatedSequence` | `sequence` | `SequenceContent` | `parse_validated_sequence` | IUPAC alphabet per type |
| `validate_sequence_alphabet` | `sequence` | — | function (shared rule) | single owner of charset |
| `ProjectName`,`ProjectDescription` | `project` | `NonEmptyString`/`str` | `parse_project_*` | name <=255; desc free |
| `ProjectType`,`ProjectStatus` | `project` | `Literal` | `parse_project_*` | closed sets |
| `AnalysisType`,`AnalysisStatus` | `analysis` | `Literal` | `parse_analysis_*` | closed sets |
| `ExecutionSeconds` | `analysis` | `NonNegativeFloatNumber` | `parse_execution_seconds` | >= 0, finite |
| `AccountName` | `account` | `NonEmptyString` | `parse_account_name` | strip, <=64 |
| `AccountStatus` | `account` | `Literal` | `parse_account_status` | closed set active/disabled |
| `PasswordHash` | `account` | `NonEmptyString` | `parse_password_hash` | secret material — never logged |
| `DisplayName` | `account` | `str` | `parse_display_name` | free text |
| `SearchQuery`,`SearchPattern` | `search` | `NonEmptyString` | `parse_search_*` | reject empty |
| `FilePath` | `files` | `NonEmptyString` | `parse_file_path` | reject empty |
| `ExportFormat`,`ReportFormat`,`ExportKind` | `files` | `Literal` | `parse_*_format`/`parse_export_kind` | closed sets |
| `EntityCount`,`ErrorMessage` | `common` | `NonNegativeIntNumber`/`NonEmptyString` | `parse_*` | shared scalars |

Tier 3 — shapes (`types/shapes/`):

| Type | Built from | Creation point | Users |
|------|-----------|----------------|-------|
| `AccountShape`,`SequenceShape` | brands | row mappers | persistence boundary |

Notes: `settings.account_id = 0` is a **scope sentinel** (global), not an
entity reference — intentionally left `int`. Report/export/notification rows
are `dict`-shaped and carry raw `int` ids (no domain model exists for them).
`BaseRepository[T, I]` and `BaseService[T, I]` are generic over the id brand,
so `get_by_id`/`delete`/`exists` are brand-checked per repository.
`AnalysisType` includes `boyer_moore` (persisted-type contract); the runnable
subset is gated separately by `AnalysisService._is_valid_analysis_type`.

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
