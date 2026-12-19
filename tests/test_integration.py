"""WS-8 integration suite: migrations, account isolation, report/export E2E.

Runs against a throwaway DuckDB in tmp_path (same pattern as test_auth).
"""

from __future__ import annotations

import pytest

from genestudio.persistence.db_manager import DatabaseManager
from genestudio.persistence.repositories.auth_repository import AuthRepository
from genestudio.services.account_service import AccountService
from genestudio.services.session import SessionContext, reset_session


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "genestudio.platform.platform_dirs.get_database_dir", lambda: tmp_path
    )
    DatabaseManager._instance = None
    manager = DatabaseManager()
    yield manager
    DatabaseManager.shutdown_if_initialized()
    DatabaseManager._instance = None
    reset_session()


@pytest.fixture
def account(tmp_db):
    """Create and sign in a fresh account; yields (service, account_id)."""
    session = SessionContext()
    svc = AccountService(repository=AuthRepository(), session=session)
    ok, result = svc.sign_up("integ_user", "password123", "Integration User")
    assert ok, result
    return svc, session.account_id


class TestMigrations:
    def test_migrations_idempotent(self, tmp_db):
        tmp_db.run_migrations()
        tmp_db.run_migrations()
        conn = tmp_db.get_connection()
        rows = conn.execute(
            "SELECT COUNT(*) FROM schema_migrations"
        ).fetchone()
        assert rows[0] >= 1

    def test_domain_tables_exist(self, tmp_db):
        conn = tmp_db.get_connection()
        for table in ("projects", "sequences", "analyses", "reports",
                      "exports", "accounts", "notifications"):
            conn.execute(f"SELECT 1 FROM {table} LIMIT 0")


class TestAccountIsolation:
    def test_two_accounts_isolated_projects(self, tmp_db):
        from genestudio.services.project_service import ProjectService

        s1, s2 = SessionContext(), SessionContext()
        repo = AuthRepository()
        a1 = AccountService(repository=repo, session=s1)
        a2 = AccountService(repository=repo, session=s2)
        assert a1.sign_up("user_one", "password123")[0]
        assert a2.sign_up("user_two", "password123")[0]

        p1 = ProjectService(account_id=s1.account_id)
        p2 = ProjectService(account_id=s2.account_id)
        ok1, _proj1 = p1.create_project("Alpha Project")
        ok2, _proj2 = p2.create_project("Beta Project")
        assert ok1 and ok2

        _, list1 = p1.list_projects()
        _, list2 = p2.list_projects()
        names1 = {p.name for p in list1}
        names2 = {p.name for p in list2}
        assert "Alpha Project" in names1
        assert "Beta Project" not in names1
        assert "Beta Project" in names2
        assert "Alpha Project" not in names2


class TestReportExportRoundtrip:
    def test_report_generate_list_open_delete(self, account, tmp_path):
        from genestudio.services.report_service import ReportService

        _svc, account_id = account
        rs = ReportService(account_id)
        row = rs.generate_report("analysis_summary", "md",
                                 title="Integration Report")
        assert row["file_path"].endswith(".md")

        rows = rs.list_reports()
        assert any(r["id"] == row["id"] for r in rows)

        assert rs.delete_report(row["id"])
        rows = rs.list_reports()
        assert not any(r["id"] == row["id"] for r in rows)

    def test_export_sequences_csv(self, account):
        from genestudio.services.export_service import ExportService
        from genestudio.services.project_service import ProjectService
        from genestudio.services.sequence_service import SequenceService

        _svc, account_id = account
        ps = ProjectService(account_id)
        ok, proj = ps.create_project("Export Test Project")
        assert ok

        ss = SequenceService(account_id)
        ok, _seqs = ss.create_sequence(
            proj.id, "exp_seq", "ATGC" * 30, sequence_type="dna")
        assert ok

        es = ExportService(account_id)
        result = es.export("sequences", "csv", source_id=proj.id,
                           output_dir=es.exports_dir())
        assert result["rows"] >= 1
        from pathlib import Path
        assert Path(result["path"]).exists()
        assert result["path"].endswith(".csv")
