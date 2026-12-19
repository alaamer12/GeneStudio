"""Notification service - backs the header notification center."""

from __future__ import annotations

from typing import Any

from genestudio.persistence.repositories.notification_repository import (
    NotificationRepository,
)
from genestudio.services.session import get_session
from genestudio.types.brands import AccountId


class NotificationService:
    """Create, list, and manage per-account notifications."""

    KINDS = ("info", "success", "warning", "error")

    def __init__(self, account_id: AccountId | None = None,
                 repository: NotificationRepository | None = None) -> None:
        # account_id None = follow the live session so pre-sign-in events
        # still land somewhere sensible (global scope).
        self._account_id = account_id
        self._repo = repository or NotificationRepository(
            account_id if account_id is not None else get_session().account_id
        )

    @property
    def _scope_id(self) -> AccountId | None:
        return self._account_id if self._account_id is not None else get_session().account_id

    def _effective_repo(self) -> NotificationRepository:
        """Repos are cheap; resolve scope lazily so sign-in retargets them."""
        return NotificationRepository(self._scope_id)

    def notify(self, title: str, body: str = "", kind: str = "info") -> dict[str, Any]:
        if kind not in self.KINDS:
            kind = "info"
        return self._effective_repo().create(
            {"account_id": self._scope_id, "title": title,
             "body": body, "kind": kind}
        )

    def list_notifications(self, limit: int = 50,
                           unread_only: bool = False) -> list[dict[str, Any]]:
        return self._effective_repo().list(
            {"limit": limit, "unread_only": unread_only}
        )

    def unread_count(self) -> int:
        return self._effective_repo().unread_count()

    def mark_read(self, notification_id: int) -> None:
        self._effective_repo().mark_read(notification_id)

    def mark_all_read(self) -> int:
        return self._effective_repo().mark_all_read()
