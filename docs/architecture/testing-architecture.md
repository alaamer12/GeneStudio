# Testing Architecture — GeneStudio Pro

## Lanes & budgets

| Lane | Tool | Scope | Gate |
|---|---|---|---|
| Unit | pytest | algorithms, models, validators, auth crypto, migrations, formatting | every PR |
| Property | hypothesis | all `*` spec properties (M1+M2) + new invariants (sequence ops, search, migrations) | every PR |
| Integration | pytest + tmp DuckDB | repositories, services, auth flows, account isolation, file importers/exporters | every PR |
| GUI/E2E | pytest + ctk in-process | page mount, control wiring, chart interactions, user journeys | CI (display-gated locally) |
| Static | ruff + mypy + uv build | lint, types, package | every PR |

## Fixture rules

- `tests/fixtures/` is the single home for test data: generated FASTA/GenBank
  (deterministic seeds), edge-case sequences (empty, ambiguous IUPAC, lowercase,
  whitespace, malformed headers, corrupt files), large-FASTA benchmark
  (generated, ~50 MB class), account fixtures, pre-seeded DB dumps.
- Generators are seeded (`random.seed`/hypothesis `@given` with
  `derandomize` where determinism needed); no binary blobs in git beyond
  small samples.
- DB tests use `tmp_path` DuckDB files — never the real `data/genestudio.db`.
- GUI tests: `pytest.mark.gui`; skip when no display; `conftest.py` creates
  one `CTk` root per session, destroys widgets + cancels `.after()` timers in
  teardown (zero lingering Tcl errors).

## No-String Rule

Test bodies name intent, never literal values: build expected results through
the same public API or explicit oracles; magic strings (SQL, JSON keys, UI
labels) live in fixtures/constants, not assertions.

## Conformance tests (executable architecture)

- Forbidden-import test: `views/` must not import `duckdb|database|repositories`.
- Parameterization audit: static test scanning repositories for f-string SQL.
- Account-isolation suite: seeded two-account DB; every repository list/get
  must return only owner rows (parameterized over repositories).
- Chart-engine contract tests: hover→tooltip, legend toggle, export non-empty,
  figure teardown (no `pyplot` figure leak — assert `plt.get_fignums()` stable).
- Property tests from `.kiro/specs/*/tasks.md` `*` items — all must pass or be
  explicitly retired with reason recorded in spec.

## Coverage honesty

Coverage is reported but never cited as correctness evidence; each suite names
the invariant or mutation it catches.
