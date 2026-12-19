"""Session context - the single source of truth for the signed-in account.

UI and services receive the principal from here (callers pass
``account_id`` explicitly; nothing downstream reads this module except the
composition root and viewmodels acting as callers).
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from genestudio.types.brands import AccountId

if TYPE_CHECKING:
    from genestudio.domain.account_model import Account


class SessionContext:
    """Holds the current account, lock state, and activity timestamp."""

    def __init__(self) -> None:
        self._account: Account | None = None
        self._locked = False
        self._last_activity = time.monotonic()
        self._observers: list[Callable[[str, object], None]] = []

    # -- account ------------------------------------------------------------

    @property
    def account(self) -> Account | None:
        return self._account

    @property
    def account_id(self) -> AccountId | None:
        return self._account.id if self._account else None

    @property
    def is_signed_in(self) -> bool:
        return self._account is not None

    @property
    def is_locked(self) -> bool:
        return self._locked and self._account is not None

    def sign_in(self, account: Account) -> None:
        self._account = account
        self._locked = False
        self.touch()
        self._notify("account", account.to_public_dict())

    def sign_out(self) -> None:
        self._account = None
        self._locked = False
        self._notify("account", None)

    # -- lock -----------------------------------------------------------------

    def lock(self) -> None:
        if self._account is not None and not self._locked:
            self._locked = True
            self._notify("locked", True)

    def unlock(self) -> None:
        if self._locked:
            self._locked = False
            self.touch()
            self._notify("locked", False)

    # -- idle tracking ---------------------------------------------------------

    def touch(self) -> None:
        self._last_activity = time.monotonic()

    @property
    def idle_seconds(self) -> float:
        return time.monotonic() - self._last_activity

    # -- observers -------------------------------------------------------------

    def add_observer(self, callback: Callable[[str, object], None]) -> None:
        if callback not in self._observers:
            self._observers.append(callback)

    def remove_observer(self, callback: Callable[[str, object], None]) -> None:
        if callback in self._observers:
            self._observers.remove(callback)

    def _notify(self, key: str, value: object) -> None:
        for callback in self._observers:
            with contextlib.suppress(Exception):
                callback(key, value)


_session: SessionContext | None = None


def get_session() -> SessionContext:
    """Process-wide session singleton."""
    global _session
    if _session is None:
        _session = SessionContext()
    return _session


def reset_session() -> None:
    """Test hook: drop the singleton."""
    global _session
    _session = None
