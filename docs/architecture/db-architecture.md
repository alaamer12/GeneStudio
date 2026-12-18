# Database Architecture — GeneStudio Pro

**Engine:** DuckDB (embedded, single-file). Version: `>=2.0.1,<3` (upgrade from
1.4.3 during Phase 2 — verify API compatibility; 2.x requires Python ≥3.11 ✓).

## Invariants

1. **Dumb store:** repositories execute SQL and map rows↔models; no business
   rules in repositories, no SQL in services/viewmodels.
2. **Account-scoped everything:** every domain table carries
   `owner_account_id`; `BaseRepository` gains a mandatory `account_id`
   constructor arg enforced by type, not convention.
3. **Parameterized only:** `?` placeholders everywhere; identifier
   interpolation (table/column names) allowed only from module-level
   constants, never request data.
4. **Transactions for multi-write:** project delete cascade, account claim,
   report+file registration, batch imports.
5. **No silent failures:** every `execute_query` failure raises typed
   `RepositoryError` with context; connection errors map to actionable UI.

## Connection lifecycle

- `DatabaseManager` singleton; per-thread pooled connections (existing).
- `initialize_schema()` → `run_migrations()` on first use: reads
  `schema_migrations`, applies pending `migrations/NNN_*.py` in order inside a
  transaction, stamps version (`schema_migrations` is the source of truth —
  DuckDB has no `PRAGMA user_version`).
- Pre-migration `backup_database()` snapshot to `<db>.bak-<ts>`; failure →
  abort startup with actionable error.
- Shutdown: `close_all_connections()` bound to `atexit` + `WM_DELETE_WINDOW`;
  pending `.after()` timers cancelled first.
- Single-instance guard: advisory lock file next to the DB; second instance
  shows "GeneStudio is already running" and exits.

## Schema deltas (vs current)

Add: `accounts`, `recovery_codes`, `auth_audit_log`, `notifications`,
`reports`, `exports`, `search_history`, `schema_migrations`.
Alter: `owner_account_id` on `projects`, `sequences`, `analyses`, `settings`,
`activity_log`; index on `(owner_account_id, …)` for hot queries.
Settings scope: `settings.account_id` column (cleaner than key-prefixing).

## Concurrency

- DuckDB single-writer file: all writes funnel through the manager; readers on
  worker threads OK. Long analyses write results at completion, not per-row.
- `execute_transaction` already exists — extend usage to all multi-write paths.

See `docs/SRS.md` §3.2 for the full table list.
