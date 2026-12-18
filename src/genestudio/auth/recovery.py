"""Recovery code generation and verification.

Codes are 128-bit random values shown to the user exactly once; only a
SHA-256 hash is persisted. Verification uses ``hmac.compare_digest`` to
avoid timing oracles. Codes are single-use.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

CODE_COUNT = 8


def generate_codes(count: int = CODE_COUNT) -> list[str]:
    """Generate ``count`` human-typeable recovery codes."""
    return [secrets.token_hex(8).upper() for _ in range(count)]


def hash_code(code: str) -> str:
    """Hash a recovery code for storage."""
    return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


def verify_code(code: str, code_hash: str) -> bool:
    """Constant-time check of a presented code against a stored hash."""
    return hmac.compare_digest(hash_code(code), code_hash)
