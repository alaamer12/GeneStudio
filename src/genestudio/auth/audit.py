"""Auth audit log writer.

Records sign-in/out, failures, lockouts, password changes, recovery use,
and account switches. Never logs passwords, hashes, or recovery codes -
callers pass only action names and non-secret detail strings.
"""

from __future__ import annotations

import contextlib
from typing import Protocol

from genestudio.types.brands import AccountId


class _AuditRepository(Protocol):
    """Minimal repo contract - keeps auth/ free of persistence imports."""

    def log_auth_event(
        self, account_id: AccountId | None, action: str, detail: str, success: bool
    ) -> None: ...


class AuditAction:
    """Canonical audit action names (SRS FR-7.8)."""

    SIGN_UP = "sign_up"
    SIGN_IN = "sign_in"
    SIGN_IN_FAILED = "sign_in_failed"
    SIGN_OUT = "sign_out"
    LOCK = "lock"
    UNLOCK = "unlock"
    LOCKOUT = "lockout"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    RECOVERY_GENERATE = "recovery_generate"
    RECOVERY_USE = "recovery_use"
    ACCOUNT_SWITCH = "account_switch"
    LEGACY_CLAIM = "legacy_claim"


class AuthAuditLog:
    """Writes auth events through the auth repository."""

    def __init__(self, repository: _AuditRepository) -> None:
        self._repo = repository

    def record(
        self,
        action: str,
        *,
        account_id: AccountId | None = None,
        detail: str = "",
        success: bool = True,
    ) -> None:
        """Append one audit row. Never raises - audit must not break auth."""
        with contextlib.suppress(Exception):
            self._repo.log_auth_event(account_id, action, detail, success)
