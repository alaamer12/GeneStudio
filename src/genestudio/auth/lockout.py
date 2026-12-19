"""Lockout / backoff policy for failed sign-in attempts.

Pure functions - the caller persists ``failed_attempts`` and
``locked_until`` on the account row. Policy (SRS FR-7.3):

- ``MAX_ATTEMPTS`` consecutive failures lock the account.
- Lock duration doubles per lockout cycle, capped at ``MAX_LOCK_SECONDS``.
- A successful sign-in resets the counter.
"""

from __future__ import annotations

from datetime import datetime, timedelta

MAX_ATTEMPTS = 5
BASE_LOCK_SECONDS = 60
MAX_LOCK_SECONDS = 3600


def next_failed_attempts(current: int) -> int:
    """Increment the failure counter."""
    return current + 1


def is_locked(locked_until: datetime | None, now: datetime | None = None) -> bool:
    """True while ``locked_until`` is in the future."""
    if locked_until is None:
        return False
    return locked_until > (now or datetime.now())


def lock_duration_seconds(lockout_count: int) -> int:
    """Exponential backoff: 60s, 120s, 240s ... capped at 1h."""
    return int(min(BASE_LOCK_SECONDS * (2 ** max(lockout_count - 1, 0)), MAX_LOCK_SECONDS))


def locked_until_for(failed_attempts: int, now: datetime | None = None) -> datetime | None:
    """Compute the lock expiry when the failure threshold is reached.

    Returns ``None`` while attempts remain below ``MAX_ATTEMPTS``.
    """
    if failed_attempts < MAX_ATTEMPTS:
        return None
    now = now or datetime.now()
    # Each lockout beyond the first doubles the duration
    cycles = (failed_attempts - MAX_ATTEMPTS) // MAX_ATTEMPTS + 1
    seconds = min(BASE_LOCK_SECONDS * (2 ** (cycles - 1)), MAX_LOCK_SECONDS)
    return now + timedelta(seconds=seconds)
