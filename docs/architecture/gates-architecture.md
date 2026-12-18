# Gates Architecture — GeneStudio Pro

## Enforcement ladder

| Rung | Mechanism | Applies to |
|---|---|---|
| 1. Compiler/linter | `ruff check` + `ruff format --check` | all code, every PR |
| 2. Types | `mypy` (strict-ish config per language-architecture.md) | all `types/`, services, repositories, viewmodels |
| 3. Tests | pytest lanes per testing-architecture.md | every PR |
| 4. Conformance | forbidden-import, parameterization, isolation suites | every PR |
| 5. Build | `uv build` wheel/sdist | release + PR |
| 6. Docs | doc-drift check (manual checklist per release) | release |

## Tier budgets

- `types/` + boundary modules: strictest typing, zero `Any` leaks.
- Services/viewmodels: typed defs required; `Any` only at Tkinter callback edges.
- Views: typed defs required; widget handles may be loosely typed where the
  toolkit forces it (documented `# type: ignore` with reason).
- `algorithms/`: typed defs required; intentionally simple types, no brands
  inside algorithm bodies (clarity > ceremony — boundary brands convert at
  service edge).

## Fail-closed rules

- CI fails on: lint error, format diff, mypy error, any test failure,
  conformance failure, build failure. No `continue-on-error`, no suppressed
  rules without an inline justification comment + tracking issue.
- `ruff`/`mypy` per-file ignores require `# noqa`/`# type: ignore` **with
  reason**; a ratchet list in `pyproject.toml` may grandfather legacy files but
  only shrinks.
- Baselines: none accepted for new code; existing violations get fixed when
  their file is touched (boy-scout rule, recorded in plan).

## Agent completion contract

Work is done only when: lint+format clean, mypy clean on touched modules,
relevant tests added/passing, docs updated same-change, no `TODO`/`pass`
stubs left in shipped paths.
