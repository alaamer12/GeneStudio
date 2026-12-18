"""WS-1 persistence tests: migrations, single-instance lock, account scoping."""

from __future__ import annotations

import duckdb
import pytest

from genestudio.persistence import migrations
from genestudio.persistence.db_manager import DatabaseManager
from genestudio.platform.single_instance import acquire_single_instance


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """Isolated DatabaseManager rooted at a temp dir."""
    monkeypatch.setattr(
        "genestudio.platform.platform_dirs.get_database_dir", lambda: tmp_path
    )
    DatabaseManager._instance = None
    manager = DatabaseManager()
    yield manager
    DatabaseManager.shutdown_if_initialized()
    DatabaseManager._instance = None


class TestMigrations:
    def test_fresh_database_gets_full_schema(self, tmp_path):
        db_file = tmp_path / "fresh.db"
        conn = duckdb.connect(str(db_file))
        try:
            applied = migrations.run_migrations(conn)
            assert applied == [1]

            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT table_name FROM information_schema.tables"
                ).fetchall()
            }
            expected = {
                "projects", "sequences", "analyses", "settings", "activity_log",
                "accounts", "recovery_codes", "auth_audit_log", "notifications",
                "reports", "exports", "search_history", "schema_migrations",
            }
            assert expected <= tables

            # owner_account_id columns exist
            for table in ("projects", "sequences", "analyses", "activity_log"):
                cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
                assert "owner_account_id" in cols

            # settings composite PK includes account_id
            cols = {r[1] for r in conn.execute("PRAGMA table_info(settings)").fetchall()}
            assert "account_id" in cols

            # schema_migrations records the applied version
            versions = {
                r[0]
                for r in conn.execute("SELECT version FROM schema_migrations").fetchall()
            }
            assert versions == {1}
        finally:
            conn.close()

    def test_migrations_are_idempotent(self, tmp_path):
        db_file = tmp_path / "idem.db"
        conn = duckdb.connect(str(db_file))
        try:
            migrations.run_migrations(conn)
            second = migrations.run_migrations(conn)
            assert second == []
        finally:
            conn.close()

    def test_preexisting_schema_upgraded(self, tmp_path):
        """A DB created by the old initialize_schema() must migrate cleanly."""
        db_file = tmp_path / "legacy.db"
        conn = duckdb.connect(str(db_file))
        try:
            # simulate legacy schema (no owner_account_id, old settings PK)
            conn.execute("""
                CREATE TABLE settings (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL,
                    value_type TEXT DEFAULT 'string', category TEXT DEFAULT 'general'
                )
            """)
            conn.execute("INSERT INTO settings (key, value) VALUES ('theme', 'dark')")
            conn.execute("""
                CREATE TABLE projects (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            migrations.run_migrations(conn)

            # legacy setting preserved under global account scope
            row = conn.execute(
                "SELECT value FROM settings WHERE key = 'theme' AND account_id = 0"
            ).fetchone()
            assert row == ("dark",)

            cols = {r[1] for r in conn.execute("PRAGMA table_info(projects)").fetchall()}
            assert "owner_account_id" in cols
        finally:
            conn.close()

    def test_database_manager_runs_migrations(self, tmp_db):
        tables = {
            r[0]
            for r in tmp_db.get_connection()
            .execute("SELECT table_name FROM information_schema.tables")
            .fetchall()
        }
        assert "accounts" in tables
        assert "schema_migrations" in tables


class TestSingleInstance:
    def test_second_acquire_fails(self, tmp_path):
        db = tmp_path / "app.db"
        first = acquire_single_instance(db)
        assert first is not None
        try:
            second = acquire_single_instance(db)
            assert second is None
        finally:
            first.release()
        # after release, a new acquire succeeds
        third = acquire_single_instance(db)
        assert third is not None
        third.release()


class TestAccountScoping:
    def test_account_scope_fragment(self):
        from genestudio.persistence.repositories.base_repository import BaseRepository

        class _Repo(BaseRepository):
            def create(self, e): return e
            def get_by_id(self, i): return None
            def update(self, e): return True
            def delete(self, i): return True
            def list(self, f=None): return []

        repo = _Repo(account_id=7)
        fragment, params = repo._account_scope()
        assert "owner_account_id = ?" in fragment
        assert "IS NULL" in fragment
        assert params == (7,)

        unscoped = _Repo(account_id=None)
        fragment, params = unscoped._account_scope()
        assert fragment == "" and params == ()

    def test_settings_repo_uses_global_scope(self, tmp_db):
        from genestudio.persistence.repositories.settings_repository import (
            SettingsRepository,
        )

        repo = SettingsRepository()
        # write a global setting
        from genestudio.domain.settings_model import Setting

        repo.create(Setting(key="_ws1_probe", value="v", value_type="string", category="general"))
        got = repo.get_by_key("_ws1_probe")
        assert got is not None and got.value == "v"

        # a second row under a different account must not leak into global reads
        conn = tmp_db.get_connection()
        conn.execute(
            "INSERT INTO settings (key, account_id, value) VALUES ('_ws1_probe', 42, 'other')"
        )
        assert repo.get_by_key("_ws1_probe").value == "v"
        assert len(repo.list()) >= 1
