"""Schema migrations for GeneStudio Pro.

Each migration is a module ``NNN_name.py`` exposing ``upgrade(conn)``.
Migrations run in version order inside a transaction and are stamped in
``schema_migrations``; ``schema_migrations`` is the single source of truth
(DuckDB has no ``PRAGMA user_version``). All DDL must be idempotent-friendly (``IF NOT EXISTS``) because a
crash mid-migration rolls back cleanly.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import duckdb


def available_migrations() -> list[tuple[int, str]]:
    """Return ``(version, module_name)`` pairs in application order."""
    found = []
    for mod in pkgutil.iter_modules(__path__):
        name = mod.name
        if name.startswith("_") or name == "__init__":
            continue
        version_str = name.split("_", 1)[0]
        if version_str.isdigit():
            found.append((int(version_str), name))
    return sorted(found)


def applied_versions(conn: duckdb.DuckDBPyConnection) -> set[int]:
    """Return the set of already-applied migration versions."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
    return {row[0] for row in rows}


def run_migrations(conn: duckdb.DuckDBPyConnection) -> list[int]:
    """Apply pending migrations in order. Returns applied version numbers."""
    applied = applied_versions(conn)
    pending = [(v, n) for v, n in available_migrations() if v not in applied]
    ran: list[int] = []

    for version, name in pending:
        module = importlib.import_module(f"{__name__}.{name}")
        conn.execute("BEGIN TRANSACTION")
        try:
            module.upgrade(conn)
            conn.execute(
                "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
                (version, name),
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        ran.append(version)

    # NOTE: DuckDB has no PRAGMA user_version (SQLite-ism); the applied
    # version set in schema_migrations is the single source of truth.
    return ran
