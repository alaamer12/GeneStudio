"""Tier 2 - account-domain brands.

Account status closed set, secret material (password hashes are brands so
logging and serialization can exclude them by type), and free-text
display names. Policy: **reject**.
"""

from __future__ import annotations

from typing import Literal, NewType

from genestudio.types.primitives import NonEmptyString, parse_non_empty_string

# Closed set.
AccountStatus = Literal["active", "disabled"]
ACCOUNT_STATUSES: tuple[AccountStatus, ...] = ("active", "disabled")

# Bounded identifier text - 1-64 chars after stripping.
MAX_ACCOUNT_NAME_LENGTH = 64
AccountName = NewType("AccountName", NonEmptyString)

# Secret material - produced only by the hashing boundary (argon2); never
# logged, never serialized into diagnostics.
PasswordHash = NewType("PasswordHash", NonEmptyString)

# Free-text display name - no rule applies beyond being text.
DisplayName = NewType("DisplayName", str)


def parse_account_status(raw: str) -> AccountStatus:
    """Creation point: one of the closed AccountStatus set."""
    lowered = raw.strip().lower()
    for member in ACCOUNT_STATUSES:
        if lowered == member:
            return member
    raise ValueError(f"Account status must be one of: {list(ACCOUNT_STATUSES)}")


def parse_account_name(raw: str) -> AccountName:
    """Creation point: non-empty username of at most 64 chars (stripped)."""
    stripped = raw.strip()
    if len(stripped) > MAX_ACCOUNT_NAME_LENGTH:
        raise ValueError(
            f"Account name cannot exceed {MAX_ACCOUNT_NAME_LENGTH} characters"
        )
    return AccountName(parse_non_empty_string(stripped))


def parse_password_hash(raw: str) -> PasswordHash:
    """Creation point: non-empty hash material from the password boundary."""
    return PasswordHash(parse_non_empty_string(raw))


def parse_display_name(raw: str) -> DisplayName:
    """Creation point: free-text display name - no rule applies."""
    return DisplayName(raw)


__all__ = [
    "ACCOUNT_STATUSES",
    "MAX_ACCOUNT_NAME_LENGTH",
    "AccountName",
    "AccountStatus",
    "DisplayName",
    "PasswordHash",
    "parse_account_name",
    "parse_account_status",
    "parse_display_name",
    "parse_password_hash",
]
