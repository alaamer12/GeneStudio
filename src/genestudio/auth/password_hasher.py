"""Argon2id password hashing seam.

OWASP-recommended parameters via argon2-cffi defaults
(time_cost=3, memory_cost=65536 KiB, parallelism=4, hash_len=32,
salt_len=16). Only hashes ever leave this module - plaintext passwords
are hashed on entry and never stored, logged, or returned.
"""

from __future__ import annotations

from typing import Protocol

from argon2 import PasswordHasher
from argon2.exceptions import (
    Argon2Error,
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)


class PasswordHasherProtocol(Protocol):
    """Hasher contract so tests can substitute a deterministic fake."""

    def hash(self, password: str) -> str: ...
    def verify(self, password_hash: str, password: str) -> bool: ...


class Argon2PasswordHasher:
    """Production hasher backed by argon2-cffi (Argon2id)."""

    def __init__(self) -> None:
        self._hasher = PasswordHasher()

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError, Argon2Error):
            return False


_default_hasher: PasswordHasherProtocol | None = None


def get_password_hasher() -> PasswordHasherProtocol:
    """Return the process-wide hasher instance."""
    global _default_hasher
    if _default_hasher is None:
        _default_hasher = Argon2PasswordHasher()
    return _default_hasher
