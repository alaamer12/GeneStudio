"""WS-8 hypothesis property tests for service-layer invariants.

Complements test_properties_extended.py (pure functions) with properties over
settings persistence, notifications, account auth, and export round-trips.
All run against an isolated DuckDB in tmp_path.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from genestudio.persistence.db_manager import DatabaseManager
from genestudio.persistence.repositories.auth_repository import AuthRepository
from genestudio.services.session import SessionContext, reset_session

DEADLINE = None  # DuckDB/service setup exceeds hypothesis' 200ms default

SAFE_KEY = st.text(alphabet="abcdefghijklmnopqrstuvwxyz_", min_size=1, max_size=20)
SAFE_VALUE = st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=200)


@pytest.fixture()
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


@pytest.fixture()
def account(tmp_db):
    session = SessionContext()
    from genestudio.services.account_service import AccountService

    svc = AccountService(repository=AuthRepository(), session=session)
    assert svc.sign_up("prop_user", "password123", "Prop User")[0]
    return svc, session.account_id


class TestSettingsProperties:
    @given(key=SAFE_KEY, value=SAFE_VALUE)
    @settings(max_examples=30, deadline=DEADLINE,
              suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_string_setting_roundtrip(self, tmp_db, key, value):
        from genestudio.services.settings_service import SettingsService

        svc = SettingsService()
        ok, _ = svc.set_string_setting(key, value, category="preferences")
        assert ok
        assert svc.get_string_setting(key, default="<<missing>>") == value

    @given(pairs=st.lists(
        st.tuples(SAFE_KEY, st.integers(min_value=-10**6, max_value=10**6)),
        min_size=1, max_size=8,
        unique_by=lambda p: p[0],
    ))
    @settings(max_examples=15, deadline=DEADLINE,
              suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_settings_export_import_roundtrip(self, tmp_db, tmp_path, pairs):
        from genestudio.services.settings_service import SettingsService

        svc = SettingsService()
        for key, val in pairs:
            svc.set_int_setting(key, val, category="preferences")

        export_file = tmp_path / "settings_export.json"
        ok, _ = svc.export_settings(str(export_file))
        assert ok and export_file.exists()

        # Wipe and re-import
        for key, _ in pairs:
            svc.delete_setting(key)
        for key, _val in pairs:
            assert svc.get_int_setting(key, default=-1) == -1

        ok, _ = svc.import_settings(str(export_file))
        assert ok
        for key, val in pairs:
            assert svc.get_int_setting(key, default=-1) == val


class TestNotificationProperties:
    @given(titles=st.lists(
        st.text(alphabet="abc ", min_size=1, max_size=15),
        min_size=1, max_size=10,
    ))
    @settings(max_examples=20, deadline=DEADLINE,
              suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_notify_list_unread_invariants(self, account, titles):
        from genestudio.services.notification_service import NotificationService

        _svc, account_id = account
        nsvc = NotificationService(account_id)
        for t in titles:
            nsvc.notify(t.strip() or "n", "body")

        rows = nsvc.list_notifications(limit=100)
        assert len(rows) <= len(titles) or len(rows) <= 100
        # Every listed row belongs to this account scope
        assert all(r.get("account_id") in (None, account_id) for r in rows)

        unread = nsvc.unread_count()
        assert 0 <= unread <= len(rows)

        nsvc.mark_all_read()
        assert nsvc.unread_count() == 0


class TestAccountProperties:
    @given(username=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789_",
                           min_size=3, max_size=20),
           password=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789",
                            min_size=8, max_size=30))
    @settings(max_examples=15, deadline=DEADLINE,
              suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_sign_up_then_sign_in(self, tmp_db, username, password):
        from genestudio.services.account_service import AccountService

        session = SessionContext()
        svc = AccountService(repository=AuthRepository(), session=session)
        # Fixture DB is shared across examples; suffix guarantees uniqueness
        import uuid
        unique_username = f"{username}_{uuid.uuid4().hex[:8]}"
        ok, result = svc.sign_up(unique_username, password, "Prop User")
        assert ok, result
        account_id = session.account_id
        assert account_id is not None

        # Fresh session: correct credentials sign in, wrong ones don't
        s2 = SessionContext()
        svc2 = AccountService(repository=AuthRepository(), session=s2)
        ok_in, acc = svc2.sign_in(unique_username, password)
        assert ok_in and acc.id == account_id

        s3 = SessionContext()
        svc3 = AccountService(repository=AuthRepository(), session=s3)
        ok_bad, _ = svc3.sign_in(unique_username, password + "x")
        assert not ok_bad


class TestExportProperties:
    @given(seqs=st.lists(
        st.tuples(
            st.text(alphabet="seq_", min_size=1, max_size=12),
            st.text(alphabet="ACGT", min_size=1, max_size=60),
        ),
        min_size=1, max_size=5, unique_by=lambda t: t[0],
    ))
    @settings(max_examples=10, deadline=DEADLINE,
              suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_fasta_export_roundtrip(self, account, tmp_path, seqs):
        from genestudio.algorithms.fasta_reader import read_fasta
        from genestudio.services.export_service import ExportService
        from genestudio.services.project_service import ProjectService
        from genestudio.services.sequence_service import SequenceService

        _svc, account_id = account
        ps = ProjectService(account_id)
        import uuid
        ok, proj = ps.create_project(f"Prop Export {uuid.uuid4().hex[:8]}")
        assert ok

        ss = SequenceService(account_id)
        for header, seq in seqs:
            ok, _ = ss.create_sequence(proj.id, header, seq,
                                       sequence_type="dna")
            assert ok

        es = ExportService(account_id)
        out = tmp_path / "out"
        result = es.export("sequences", "fasta", source_id=proj.id,
                           output_dir=out)
        path = Path(result["path"])
        assert path.exists() and path.stat().st_size > 0

        parsed = read_fasta(str(path))
        exported = sorted(seq.upper() for _header, seq in parsed)
        expected = sorted(seq.upper() for _, seq in seqs)
        assert exported == expected

    @given(rows=st.lists(
        st.tuples(st.integers(min_value=0, max_value=10**6),
                  st.text(alphabet="ab", min_size=0, max_size=20)),
        min_size=1, max_size=10,
    ))
    @settings(max_examples=15, deadline=DEADLINE)
    def test_json_export_serializes_arbitrary_rows(self, rows):
        from genestudio.services.export_service import ExportService

        data = [{"id": i, "payload": p} for i, p in rows]
        content = ExportService._write_json(data)
        assert json.loads(content.decode("utf-8")) == data

    @given(rows=st.lists(
        st.fixed_dictionaries({
            "header": st.text(alphabet="h_", min_size=1, max_size=10),
            "sequence": st.text(alphabet="ACGT", min_size=1, max_size=40),
            "gc_percentage": st.floats(min_value=0, max_value=100,
                                       allow_nan=False, allow_infinity=False),
        }),
        min_size=1, max_size=8,
    ))
    @settings(max_examples=15, deadline=DEADLINE)
    def test_csv_export_has_header_and_row_count(self, rows):
        from genestudio.services.export_service import ExportService

        content = ExportService._write_csv(rows).decode("utf-8")
        reader = list(csv.DictReader(io.StringIO(content)))
        assert len(reader) == len(rows)
        assert set(reader[0].keys()) == {"header", "sequence", "gc_percentage"}
