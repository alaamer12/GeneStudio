# Changelog

All notable changes to GeneStudio Pro. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions are SemVer.

## [Unreleased]

### Changed

- **Typing hardening (tiers adoption completed)** - domain ids are now nominal
  brands (`AccountId`, `ProjectId`, `SequenceId`, `AnalysisId`) plumbed through
  domain models, repositories, services, session, and auth audit. `from_dict`
  row mappers and `make_*` functions are the single creation points;
  `BaseRepository[T, I]` / `BaseService[T, I]` are generic over the id brand.
  `JsonObject` names the previously anonymous `dict[str, Any]` bags.
  Catalog: `docs/architecture/language-architecture.md`.

## [1.1.0] - 2026-XX-XX

First feature-complete release after the WS-0..WS-9 engineering program
(`docs/ENGINEERING_PLAN.md`).

### Added

- **Local accounts & auth** - Argon2id password hashing, sign-up/sign-in,
  lockout, recovery codes, audit log, session idle-lock, account-scoped
  data isolation on every domain table
- **Persistence hardening** - versioned DuckDB migrations, pre-migration
  `EXPORT DATABASE` backups, single-instance lock, window-state restore
- **Settings system** - bound settings page (theme, fonts, autosave,
  limits), per-user DuckDB overrides over package defaults, export/import
- **Shell completion** - notification center, global search with
  deep-links, footer status, account menu
- **Animated chart engine** - matplotlib OO + TkAgg blitting, tween
  scheduler (ease-out, reduced-motion aware), hover crosshair, clamped
  tooltip, legend toggle, zoom/pan, PNG/SVG/PDF export; all chart
  components refactored onto it
- **Page completion** - reports (HTML/PDF/Markdown templates), exports
  (FASTA/GenBank/CSV/JSON/XLSX with history + notifications), help pages,
  workspace open-file + in-editor find + undo/redo history, analysis
  templates, pagination wiring
- **Sequence formats** - GenBank and CSV importers, GenBank export
- **Testing lanes** - hypothesis property suites (algorithms, formats,
  services, platform), integration suite (migrations, isolation,
  report/export E2E), ported integration harness (6 suites), GUI smoke
  lane, fixtures factory
- **Architecture enforcement** - tiered `src/genestudio/` topology,
  import-linter contracts, AST boundary test, `AGENTS.md` rulebook,
  SRS v1.1 + architecture pillar docs + ADR-0001

### Fixed

- `find_approximate_matches` missed end-of-text matches in the
  edit-distance branch
- KMP fallback could skip text characters
- `ResourceManager` self-deadlock on first `get_memory_manager()` call
- Repository `limit`/`offset` filters crashed DuckDB parser
- `VirtualScrollManager` unclamped scroll range past end of list
- `SearchIndex` crashed indexing rows with `datetime` metadata
- Pie chart normalization bug for single-element data
- Animation scheduler duplicate pending-handle assignment

### Removed

- PyPika dependency (zero imports; parameterized SQL used throughout)
- Undeclared pandas/seaborn usage
- Root-level `test_sequence_management.py` (coverage moved to `tests/`)
- Stale docs (`IMPLEMENTATION_PLAN.md`, `TECHNICAL_ARCHITECTURE.md`,
  `QUICK_SUMMARY.md`, `PYPIKA_USAGE.md`) - archived or removed

### Changed

- Version bumped to 1.1.0; lint debt burned down - all previously
  ignored ruff rules re-enabled
