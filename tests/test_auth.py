"""WS-2 auth tests: hasher, lockout, recovery, account service, isolation."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from genestudio.auth import (
    generate_codes,
    hash_code,
    is_locked,
    locked_until_for,
    verify_code,
)
from genestudio.auth.password_hasher import Argon2PasswordHasher
from genestudio.domain.account_model import Account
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
def service(tmp_db):
    session = SessionContext()
    return AccountService(repository=AuthRepository(), session=session), session


class TestPasswordHasher:
    def test_roundtrip(self):
        h = Argon2PasswordHasher()
        digest = h.hash("correct horse battery staple")
        assert digest != "correct horse battery staple"
        assert h.verify(digest, "correct horse battery staple")
        assert not h.verify(digest, "wrong password")

    def test_hashes_are_salted(self):
        h = Argon2PasswordHasher()
        assert h.hash("same") != h.hash("same")

    def test_garbage_hash_returns_false(self):
        h = Argon2PasswordHasher()
        assert not h.verify("not-a-valid-argon2-hash", "anything")


class TestLockoutPolicy:
    def test_below_threshold_no_lock(self):
        assert locked_until_for(4) is None

    def test_threshold_locks(self):
        until = locked_until_for(5)
        assert until is not None and until > datetime.now()

    def test_is_locked(self):
        assert is_locked(datetime.now() + timedelta(minutes=1))
        assert not is_locked(datetime.now() - timedelta(minutes=1))
        assert not is_locked(None)

    def test_backoff_caps(self):
        # many cycles still capped at 1h
        until = locked_until_for(5 + 10 * 5)
        assert until is not None
        assert until <= datetime.now() + timedelta(hours=1, seconds=5)


class TestRecoveryCodes:
    def test_generate_unique(self):
        codes = generate_codes(8)
        assert len(codes) == 8 and len(set(codes)) == 8

    def test_hash_verify_roundtrip(self):
        code = generate_codes(1)[0]
        assert verify_code(code.lower(), hash_code(code))
        assert not verify_code("DEADBEEF" * 4, hash_code(code))


class TestAccountService:
    def test_sign_up_signs_in_and_audits(self, service):
        svc, session = service
        ok, result = svc.sign_up("alice", "password123", "Alice A")
        assert ok and isinstance(result, Account)
        assert session.is_signed_in
        assert session.account.username == "alice"

        events = svc.get_audit_events()
        actions = {e["action"] for e in events}
        assert "sign_up" in actions
        # audit must never contain the password
        blob = " ".join(str(e) for e in events)
        assert "password123" not in blob

    def test_duplicate_username_rejected(self, service):
        svc, _ = service
        assert svc.sign_up("bob", "password123")[0]
        ok, msg = svc.sign_up("bob", "password123")
        assert not ok and "already exists" in str(msg)

    def test_short_password_rejected(self, service):
        svc, _ = service
        ok, msg = svc.sign_up("carol", "short")
        assert not ok and "at least" in str(msg)

    def test_sign_in_and_out(self, service):
        svc, session = service
        svc.sign_up("dave", "password123")
        session.sign_out()
        assert not session.is_signed_in
        ok, _ = svc.sign_in("dave", "password123")
        assert ok and session.is_signed_in
        svc.sign_out()
        assert not session.is_signed_in

    def test_failed_attempts_lockout(self, service):
        svc, session = service
        svc.sign_up("erin", "password123")
        session.sign_out()
        for _ in range(4):
            ok, _ = svc.sign_in("erin", "wrong-password")
            assert not ok
        ok, msg = svc.sign_in("erin", "wrong-password")
        assert not ok
        # now locked: even the correct password is refused
        ok, msg = svc.sign_in("erin", "password123")
        assert not ok and "locked" in str(msg).lower()

    def test_change_password(self, service):
        svc, session = service
        svc.sign_up("frank", "password123")
        ok, _msg = svc.change_password(session.account_id, "password123", "newpassword9")
        assert ok
        session.sign_out()
        assert svc.sign_in("frank", "password123")[0] is False
        assert svc.sign_in("frank", "newpassword9")[0] is True

    def test_recovery_code_reset(self, service):
        svc, session = service
        svc.sign_up("grace", "password123")
        account_id = session.account_id
        ok, codes = svc.generate_recovery_codes(account_id)
        assert ok and len(codes) == 8
        session.sign_out()

        ok, _msg = svc.reset_password_with_code("grace", codes[0], "brandnewpass1")
        assert ok
        # single-use: same code fails now
        ok, _msg = svc.reset_password_with_code("grace", codes[0], "anotherpass1")
        assert not ok
        assert svc.sign_in("grace", "brandnewpass1")[0] is True

    def test_legacy_claim_first_account(self, service, tmp_db):
        """FR-7.7: first account owns all pre-auth NULL-owner rows."""
        conn = tmp_db.get_connection()
        conn.execute(
            "INSERT INTO projects (id, name, owner_account_id) VALUES (900, 'old', NULL)"
        )
        svc, _session = service
        ok, account = svc.sign_up("first", "password123")
        assert ok
        row = conn.execute(
            "SELECT owner_account_id FROM projects WHERE name = 'old'"
        ).fetchone()
        assert row[0] == account.id

    def test_second_account_does_not_steal_rows(self, service):
        svc, session = service
        svc.sign_up("first", "password123")
        session.sign_out()
        svc.sign_up("second", "password123")
        conn = svc._repo.db_manager.get_connection()
        owned = conn.execute(
            "SELECT COUNT(*) FROM projects WHERE owner_account_id = ?",
            (session.account_id,),
        ).fetchone()[0]
        # 'second' owns only its own (zero) projects - first's stay with first
        assert owned == 0


class TestAccountIsolation:
    def test_project_repo_scopes_by_account(self, service, tmp_db):
        from genestudio.persistence.repositories.project_repository import (
            ProjectRepository,
        )

        svc, session = service
        svc.sign_up("iso1", "password123")
        id1 = session.account_id
        session.sign_out()
        svc.sign_up("iso2", "password123")
        id2 = session.account_id
        session.sign_out()

        conn = tmp_db.get_connection()
        for i, (name, owner) in enumerate(
            (("p-one", id1), ("p-two", id2), ("p-legacy", None)), start=901
        ):
            conn.execute(
                "INSERT INTO projects (id, name, owner_account_id) VALUES (?, ?, ?)",
                (i, name, owner),
            )

        repo1 = ProjectRepository(account_id=id1)
        names1 = {p.name for p in repo1.list()}
        assert names1 == {"p-one", "p-legacy"}

        repo2 = ProjectRepository(account_id=id2)
        names2 = {p.name for p in repo2.list()}
        assert names2 == {"p-two", "p-legacy"}

        unscoped = ProjectRepository(account_id=None)
        assert len(unscoped.list()) == 3
