# Error Architecture & Handling Conventions — GeneStudio Pro

> **Scope:** Error contracts, structured error codes, payload formats, and placement strategy for GeneStudio Pro.
> **Philosophy:** Explicit failure contracts and structured, leak-free error diagnostics. Every failure that
> crosses a layer boundary is a typed `GeneStudioError` with a stable machine-readable code; users see
> `user_message`, logs see `to_dict()`.

---

## 1. Error Contract Philosophy

**Chosen Contract Paradigm:** Model B — Typed Domain Exceptions with Boundaries.

There is exactly one exception tree. `GeneStudioError` (`src/genestudio/domain/error_handling.py`)
is the root; every layer-specific error derives from it. The former third trees — bare
`RepositoryError(Exception)` and bare `ServiceError`/`EntityNotFoundError(Exception)` — were
unified into this tree (they now carry `DB-002`, `SVC-001`, `SVC-002`). Raising a bare
`Exception`/`ValueError` across a tier boundary is a defect.

| Operational Category | Expected Failure Behavior | Handling Mechanism | Boundary Supervisor |
|---|---|---|---|
| **Fatal / Unrecoverable** | Process cannot continue (corrupt DB, lock failure) | Raise `GeneStudioError` subclass; startup aborts | `main.py` entry point |
| **Expected Domain Rejection** | Validation, not-found, permission, bad input | Typed exception propagates to caller | ViewModel try/except → toast/dialog; service `tuple[bool, str]` returns where the page contract already expects them |
| **Optional Side-Effect** | Non-critical path (autosave, telemetry, network) | `safe_execute()` / `handle_error(suppress=True)` → logged, flow continues | Local call site |
| **UI Render Failure** | A page/component throws during draw | `ErrorBoundary` widget catches, shows retry/details UI | `ui/components/error_boundary.py` wraps all 12 pages |

Boundary rules:

- **algorithms/** never raises `GeneStudioError` — pure compute returns values or raises
  stdlib exceptions; `algorithm_service` is the translation boundary into `AlgorithmError`.
- **persistence/** raises `RepositoryError`/`DatabaseError` only; it never shows UI.
- **services/** raise `ServiceError`/`EntityNotFoundError`/`ValidationError`; they never touch widgets.
- **ui/** catches at the ViewModel/page boundary and renders `user_message` + recovery suggestions;
  it never logs raw `str(exc)` to the user.

---

## 2. Structured Error Representation (Payload Shape)

**Chosen Payload Shape:** Option 1 — Code + Segregated Message, implemented by `GeneStudioError`.

```text
GeneStudioError
├── code                "DB-002"            machine-readable registry key (stable, never renamed)
├── message             internal diagnostic  → logs, ErrorDetailsDialog, support
├── user_message        user-facing string   → toasts/dialogs ONLY (defaults per category)
├── category            ErrorCategory enum   validation|database|file_system|network|algorithm|
│                                          memory|permission|configuration|user_input|system|service
├── severity            ErrorSeverity enum   low|medium|high|critical → log level mapping
├── context             ErrorContext         operation, component, user_id, session_id,
│                                          timestamp, additional_data (field/query/table/...)
├── cause               chained exception    → __cause__ preserved (B904 raise-from enforced)
├── recovery_suggestions list[str]           actionable next steps shown to the user
└── to_dict()           serialized form      → logger extra=, reports, future telemetry
```

### Invariants:

1. **Zero Information Leakage:** `message`, `context.additional_data`, `cause`, and `stack_trace`
   are internal. Only `user_message` and `recovery_suggestions` may reach a widget. `user_message`
   defaults are generated per `ErrorCategory` and contain no paths, queries, or internals.
2. **Actionable Feedback:** Every user-visible error carries at least the category default
   ("what happened") plus recovery suggestions where the subclass defines them (DB, FS, NET,
   MEM, PERM, CFG all ship defaults).
3. **Stable Codes:** `code` values are allocated once and never reused or renamed — they appear
   in logs, bug reports, and tests.
4. **Chaining:** Wrapping preserves `cause=`; `ErrorHandler` flattens `category:ClassName` keys
   for statistics.

---

## 3. Organization & File Distribution

**Chosen Distribution Strategy:** Option B — Single Centralized Registry with boundary-local subclasses.

```text
src/genestudio/
├── domain/error_handling.py        # GeneStudioError tree, ErrorContext, ErrorHandler,
│                                   #   with_error_handling, safe_execute, validators
├── persistence/repositories/
│   └── base_repository.py          # RepositoryError (DB-002) — persistence boundary
└── services/base_service.py        # ServiceError (SVC-001), EntityNotFoundError (SVC-002)
                                    #   — service boundary
```

### Rules:

1. **No Ad-Hoc Construction:** `raise Exception("...")` or `raise ValueError` across a tier
   boundary is prohibited; construct the typed subclass (or wrap via `handle_error`, which
   converts foreign exceptions to `GeneStudioError` with `cause` set).
2. **Factory Discipline:** Domain helpers (`validate_not_none`, `validate_file_exists`,
   `validate_memory_usage`, `create_error_context`) are the sanctioned constructors for the
   common cases; subclasses add their diagnostic fields (`field`, `query`, `filepath`, ...).
3. **Visibility & Scope:** Codes and categories are importable by any tier (domain is a leaf);
   `to_dict()` output is for logs/reports — internal fields stay encapsulated from users.

---

## 4. Machine-Readable Error Code Registry

Format: `{DOMAIN_PREFIX}-{NUMERIC_ID}`. Allocated codes are permanent.

| Code | Class | Domain / Module | Subsystem / Layer |
|---|---|---|---|
| `ERR-000` | `GeneStudioError` | core | domain — fallback for unclassified failures |
| `VAL-001` | `ValidationError` | validation | domain/services — input contract rejection |
| `DB-001` | `DatabaseError` | persistence | domain — database operation failure |
| `DB-002` | `RepositoryError` | persistence | repositories — driver/SQL boundary wrap |
| `FS-001` | `FileSystemError` | platform | domain — file/path operation failure |
| `NET-001` | `NetworkError` | platform | domain/services — connectivity failure |
| `ALG-001` | `AlgorithmError` | algorithms | services — analysis execution failure |
| `MEM-001` | `MemoryError` | platform | domain — resource-limit rejection |
| `PERM-001` | `PermissionError` | auth/platform | domain — access-rights failure |
| `CFG-001` | `ConfigurationError` | config | domain — settings/theme load failure |
| `SVC-001` | `ServiceError` | services | business-logic operation failure |
| `SVC-002` | `EntityNotFoundError` | services | expected not-found outcome (severity LOW) |

New codes: claim the next free number in the owning prefix; never renumber. Auth failures
currently surface as `ServiceError`/`ValidationError` — a dedicated `AUTH-0xx` range is an
open decision (§8 of `seams-architecture.md` tracks auth boundary work).

---

## 5. Aggregation & Flattening

- **Batch/parallel:** `ErrorHandler.error_counts` aggregates by `category:ClassName`; per-item
  failures inside batch operations keep their item identifiers in `context.additional_data`
  (e.g. sequence id, chunk index) so a composite report never loses which item failed.
- **Causal chains:** `cause=` chaining is mandatory at wrap points (ruff B904 enforced); logs
  record `to_dict()['cause']` and `stack_trace` for indexing.
- **Statistics:** `ErrorHandler.get_error_statistics()` exposes totals and top-10 for the
  notification center / diagnostics surface; `clear_statistics()` resets per session.
- **Suppression path:** `safe_execute` returns `(False, default)` after logging — callers must
  treat the default as "operation skipped", never as success data.
