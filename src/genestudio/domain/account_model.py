"""Account domain model."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from genestudio.types.brands import (
    AccountId,
    AccountName,
    AccountStatus,
    DisplayName,
    EntityCount,
    PasswordHash,
    parse_account_name,
    parse_account_status,
    parse_entity_count,
    parse_password_hash,
)

_ZERO_ATTEMPTS: EntityCount = parse_entity_count(0)


@dataclass
class Account:
    """A local user account. Password material lives only as a hash.

    ``id`` is ``None`` until the account is persisted (``AuthRepository.create``
    assigns it); persisted accounts always carry a positive ``AccountId``.
    """

    username: AccountName
    password_hash: PasswordHash
    display_name: DisplayName
    id: AccountId | None = None
    status: AccountStatus = "active"  # active | disabled
    failed_attempts: EntityCount = _ZERO_ATTEMPTS
    locked_until: datetime | None = None
    created_at: datetime | None = None
    last_login_at: datetime | None = None

    @property
    def is_locked(self) -> bool:
        """True while ``locked_until`` is in the future."""
        return self.locked_until is not None and self.locked_until > datetime.now()

    def validate(self) -> None:
        """Validate account invariants - delegates to the brands' creation
        points (runtime guard for callers that bypass the static types)."""
        parse_account_name(self.username)
        parse_password_hash(self.password_hash)
        parse_account_status(self.status)
        parse_entity_count(self.failed_attempts)

    def to_public_dict(self) -> dict[str, Any]:
        """Serialize for UI display - never exposes credential material."""
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name or self.username,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }


@dataclass
class RecoveryCode:
    """A single-use password recovery code (hash stored, plaintext shown once)."""

    id: int = 0
    account_id: AccountId | None = None
    code_hash: str = ""
    used: bool = False
    created_at: datetime | None = None
