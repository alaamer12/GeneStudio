"""Account service - local authentication workflows.

Orchestrates the auth package (hasher, lockout, recovery, audit) with the
auth repository. All credential material is hashed before it touches the
database; audit events never contain secrets.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from genestudio.auth import (
    AuditAction,
    AuthAuditLog,
    generate_codes,
    get_password_hasher,
    hash_code,
    is_locked,
    locked_until_for,
    next_failed_attempts,
    verify_code,
)
from genestudio.auth.password_hasher import PasswordHasherProtocol
from genestudio.domain.account_model import Account
from genestudio.persistence.repositories.auth_repository import AuthRepository
from genestudio.persistence.repositories.base_repository import RepositoryError
from genestudio.services.session import SessionContext, get_session
from genestudio.types.brands import (
    AccountId,
    parse_account_name,
    parse_display_name,
    parse_entity_count,
    parse_password_hash,
)

MIN_PASSWORD_LENGTH = 8
MAX_USERNAME_LENGTH = 64


class AccountService:
    """Sign-up, sign-in, lockout, recovery, and account management."""

    def __init__(
        self,
        repository: AuthRepository | None = None,
        hasher: PasswordHasherProtocol | None = None,
        session: SessionContext | None = None,
    ) -> None:
        self._repo = repository or AuthRepository()
        self._hasher = hasher or get_password_hasher()
        self._audit = AuthAuditLog(self._repo)
        self._session = session or get_session()

    # -- queries ---------------------------------------------------------------

    def list_accounts(self) -> list[Account]:
        return self._repo.list()

    def account_count(self) -> int:
        return self._repo.count()

    # -- sign up -----------------------------------------------------------------

    def sign_up(
        self,
        username: str,
        password: str,
        display_name: str = "",
    ) -> tuple[bool, Account | str]:
        """Create an account. First-ever account claims all legacy rows."""
        username = (username or "").strip()
        if not username:
            return False, "Username is required"
        if len(username) > MAX_USERNAME_LENGTH:
            return False, f"Username cannot exceed {MAX_USERNAME_LENGTH} characters"
        if len(password or "") < MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters"

        if self._repo.get_by_username(username) is not None:
            return False, "Username already exists"

        account = Account(
            username=parse_account_name(username),
            password_hash=parse_password_hash(self._hasher.hash(password)),
            display_name=parse_display_name(display_name.strip() or username),
            created_at=datetime.now(),
        )
        try:
            account = self._repo.create(account)
        except RepositoryError as e:
            return False, f"Could not create account: {e}"

        # FR-7.7: first account claims all pre-auth (NULL-owner) rows.
        if self._repo.count() == 1 and account.id is not None:
            try:
                self._repo.claim_unowned_rows(account.id)
                self._audit.record(
                    AuditAction.LEGACY_CLAIM,
                    account_id=account.id,
                    detail="first account claimed legacy rows",
                )
            except RepositoryError as e:
                self._audit.record(
                    AuditAction.LEGACY_CLAIM,
                    account_id=account.id,
                    detail=f"claim failed: {e}",
                    success=False,
                )

        self._audit.record(AuditAction.SIGN_UP, account_id=account.id,
                           detail=f"username={username}")
        self._session.sign_in(account)
        return True, account

    # -- sign in -----------------------------------------------------------------

    def sign_in(self, username: str, password: str) -> tuple[bool, Account | str]:
        username = (username or "").strip()
        account = self._repo.get_by_username(username)

        if account is None:
            self._audit.record(
                AuditAction.SIGN_IN_FAILED, detail=f"unknown user '{username}'",
                success=False,
            )
            return False, "Invalid username or password"

        if account.status != "active":
            self._audit.record(AuditAction.SIGN_IN_FAILED, account_id=account.id,
                               detail="disabled account", success=False)
            return False, "This account is disabled"

        if is_locked(account.locked_until):
            self._audit.record(AuditAction.SIGN_IN_FAILED, account_id=account.id,
                               detail="account locked", success=False)
            return False, "Account is temporarily locked. Try again later."

        if not self._hasher.verify(account.password_hash, password or ""):
            account.failed_attempts = parse_entity_count(
                next_failed_attempts(account.failed_attempts))
            locked_until = locked_until_for(account.failed_attempts)
            if locked_until is not None and not is_locked(account.locked_until):
                account.locked_until = locked_until
                self._audit.record(
                    AuditAction.LOCKOUT, account_id=account.id,
                    detail=f"locked until {locked_until.isoformat()}",
                )
            self._repo.update(account)
            self._audit.record(
                AuditAction.SIGN_IN_FAILED, account_id=account.id,
                detail=f"bad password (attempt {account.failed_attempts})",
                success=False,
            )
            if is_locked(account.locked_until):
                return False, "Too many failed attempts. Account locked."
            return False, "Invalid username or password"

        # Success: reset counters, stamp login, enter session.
        account.failed_attempts = parse_entity_count(0)
        account.locked_until = None
        account.last_login_at = datetime.now()
        self._repo.update(account)
        self._audit.record(AuditAction.SIGN_IN, account_id=account.id,
                           detail=f"username={username}")
        self._session.sign_in(account)
        return True, account

    # -- sign out / lock ------------------------------------------------------------

    def sign_out(self) -> None:
        account = self._session.account
        if account is not None:
            self._audit.record(AuditAction.SIGN_OUT, account_id=account.id,
                               detail=f"username={account.username}")
        self._session.sign_out()

    def lock(self) -> None:
        account = self._session.account
        if account is not None:
            self._audit.record(AuditAction.LOCK, account_id=account.id)
        self._session.lock()

    def unlock(self, password: str) -> tuple[bool, str]:
        account = self._session.account
        if account is None or not self._session.is_locked:
            return False, "Session is not locked"
        if not self._hasher.verify(account.password_hash, password or ""):
            self._audit.record(AuditAction.UNLOCK, account_id=account.id,
                               detail="bad password", success=False)
            return False, "Incorrect password"
        self._audit.record(AuditAction.UNLOCK, account_id=account.id)
        self._session.unlock()
        return True, "Unlocked"

    # -- password change ------------------------------------------------------------

    def change_password(
        self, account_id: AccountId, current_password: str, new_password: str
    ) -> tuple[bool, str]:
        account = self._repo.get_by_id(account_id)
        if account is None:
            return False, "Account not found"
        if len(new_password or "") < MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
        if not self._hasher.verify(account.password_hash, current_password or ""):
            self._audit.record(AuditAction.PASSWORD_CHANGE, account_id=account_id,
                               detail="bad current password", success=False)
            return False, "Current password is incorrect"
        account.password_hash = parse_password_hash(self._hasher.hash(new_password))
        account.failed_attempts = parse_entity_count(0)
        account.locked_until = None
        self._repo.update(account)
        self._audit.record(AuditAction.PASSWORD_CHANGE, account_id=account_id)
        return True, "Password changed"

    # -- recovery codes ---------------------------------------------------------------

    def generate_recovery_codes(self, account_id: AccountId) -> tuple[bool, list[str] | str]:
        """Replace the account's recovery codes; plaintext returned once."""
        account = self._repo.get_by_id(account_id)
        if account is None:
            return False, "Account not found"
        codes = generate_codes()
        self._repo.delete_recovery_codes(account_id)
        self._repo.add_recovery_codes(account_id, [hash_code(c) for c in codes])
        self._audit.record(AuditAction.RECOVERY_GENERATE, account_id=account_id,
                           detail=f"{len(codes)} codes issued")
        return True, codes

    def reset_password_with_code(
        self, username: str, code: str, new_password: str
    ) -> tuple[bool, str]:
        """Password reset via a single-use recovery code (FR-7.4)."""
        if len(new_password or "") < MIN_PASSWORD_LENGTH:
            return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
        account = self._repo.get_by_username((username or "").strip())
        if account is None or account.id is None:
            return False, "Account not found"

        matched_hash = None
        recovery_hashes = self._repo.get_unused_recovery_hashes(account.id) or []
        for stored in recovery_hashes:
            if verify_code(code or "", stored):
                matched_hash = stored
                break
        if matched_hash is None:
            self._audit.record(AuditAction.PASSWORD_RESET, account_id=account.id,
                               detail="invalid recovery code", success=False)
            return False, "Invalid recovery code"

        self._repo.mark_recovery_code_used(matched_hash)
        account.password_hash = parse_password_hash(self._hasher.hash(new_password))
        account.failed_attempts = parse_entity_count(0)
        account.locked_until = None
        self._repo.update(account)
        self._audit.record(AuditAction.PASSWORD_RESET, account_id=account.id,
                           detail="password reset via recovery code")
        return True, "Password reset"

    # -- fast account switcher support --------------------------------------------------

    def switch_account(self, username: str, password: str) -> tuple[bool, Account | str]:
        """Sign out current session and sign in as another account."""
        self.sign_out()
        result = self.sign_in(username, password)
        if result[0]:
            account = self._session.account
            if account is not None:
                self._audit.record(AuditAction.ACCOUNT_SWITCH,
                                   account_id=account.id,
                                   detail=f"switched to {username}")
        return result

    def get_audit_events(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._repo.get_auth_events(limit=limit)
