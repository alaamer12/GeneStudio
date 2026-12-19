"""Migration 001 - baseline schema + account/auth/reporting tables.

Idempotent: safe to run on fresh databases and on databases created by the
pre-migration ``initialize_schema()`` (all statements use IF NOT EXISTS or
existence guards).
"""

from __future__ import annotations

from typing import Any


def _column_exists(conn: Any, table: str, column: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row[1] == column for row in rows)


def _table_exists(conn: Any, table: str) -> bool:
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_name = ?",
        (table,),
    ).fetchall()
    return bool(rows)


def upgrade(conn: Any) -> None:
    # -- Core domain tables (moved from DatabaseManager.initialize_schema) --
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'sequence_analysis',
            description TEXT,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            modified_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active',
            sequence_count INTEGER DEFAULT 0,
            analysis_count INTEGER DEFAULT 0,
            metadata TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sequences (
            id INTEGER PRIMARY KEY,
            project_id INTEGER REFERENCES projects(id),
            header TEXT NOT NULL,
            sequence TEXT,
            sequence_type TEXT DEFAULT 'dna',
            length INTEGER,
            gc_percentage REAL,
            notes TEXT,
            tags TEXT,
            file_path TEXT,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY,
            project_id INTEGER REFERENCES projects(id),
            sequence_id INTEGER REFERENCES sequences(id),
            analysis_type TEXT NOT NULL,
            parameters TEXT,
            results TEXT,
            status TEXT DEFAULT 'pending',
            error_message TEXT,
            execution_time REAL,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY,
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            description TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # -- Settings: rebuild with composite (key, account_id) scope ---------
    # account_id = 0 means global/app-level; NULL is not allowed in PKs.
    if _table_exists(conn, "settings") and not _column_exists(conn, "settings", "account_id"):
        conn.execute("""
            CREATE TABLE settings_new (
                key TEXT NOT NULL,
                account_id INTEGER NOT NULL DEFAULT 0,
                value TEXT NOT NULL,
                value_type TEXT DEFAULT 'string',
                category TEXT DEFAULT 'general',
                PRIMARY KEY (key, account_id)
            )
        """)
        conn.execute(
            "INSERT INTO settings_new (key, account_id, value, value_type, category) "
            "SELECT key, 0, value, value_type, category FROM settings"
        )
        conn.execute("DROP TABLE settings")
        conn.execute("ALTER TABLE settings_new RENAME TO settings")
    else:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT NOT NULL,
                account_id INTEGER NOT NULL DEFAULT 0,
                value TEXT NOT NULL,
                value_type TEXT DEFAULT 'string',
                category TEXT DEFAULT 'general',
                PRIMARY KEY (key, account_id)
            )
        """)

    # -- Account ownership columns (nullable until WS-2 claim) -----------
    for table in ("projects", "sequences", "analyses", "activity_log"):
        if not _column_exists(conn, table, "owner_account_id"):
            conn.execute(f"ALTER TABLE {table} ADD COLUMN owner_account_id INTEGER")

    # -- Auth / account tables (WS-2 consumes these) ----------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            status TEXT NOT NULL DEFAULT 'active',
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            locked_until TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login_at TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS recovery_codes (
            id INTEGER PRIMARY KEY,
            account_id INTEGER NOT NULL REFERENCES accounts(id),
            code_hash TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS auth_audit_log (
            id INTEGER PRIMARY KEY,
            account_id INTEGER,
            action TEXT NOT NULL,
            detail TEXT,
            success INTEGER NOT NULL DEFAULT 1,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # -- Product tables ----------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY,
            account_id INTEGER,
            title TEXT NOT NULL,
            body TEXT,
            kind TEXT DEFAULT 'info',
            read INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY,
            account_id INTEGER,
            title TEXT NOT NULL,
            project_id INTEGER,
            file_path TEXT,
            format TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS exports (
            id INTEGER PRIMARY KEY,
            account_id INTEGER,
            kind TEXT NOT NULL,
            file_path TEXT NOT NULL,
            params TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY,
            account_id INTEGER,
            query TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # -- Indexes -----------------------------------------------------------
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sequences_project_id ON sequences(project_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_project_id ON analyses(project_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_sequence_id ON analyses(sequence_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_timestamp ON activity_log(timestamp)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_owner ON projects(owner_account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sequences_owner ON sequences(owner_account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_owner ON analyses(owner_account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_settings_account ON settings(account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_recovery_account ON recovery_codes(account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notifications_account ON notifications(account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_reports_account ON reports(account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_exports_account ON exports(account_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_search_history_account ON search_history(account_id)")
