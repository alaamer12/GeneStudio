"""Persistence for the notifications table (notification center)."""

from __future__ import annotations

import builtins
from typing import Any

from genestudio.persistence.repositories.base_repository import (
    BaseRepository,
    RepositoryError,
)


class NotificationRepository(BaseRepository[dict[str, Any], int]):
    """Row access for ``notifications``; rows scoped by ``account_id``.

    Unlike domain tables this one has no legacy NULL-owner claim semantics:
    signed-out (``account_id=None``) sees only global (NULL) notifications,
    never another account's.
    """

    def _account_scope(self, alias: str = "") -> tuple[str, tuple[Any, ...]]:
        prefix = f"{alias}." if alias else ""
        if self.account_id is None:
            return f"{prefix}account_id IS NULL", ()
        return (
            f"({prefix}account_id = ? OR {prefix}account_id IS NULL)",
            (self.account_id,),
        )

    def create(self, entity: dict[str, Any]) -> dict[str, Any]:
        try:
            conn = self.db_manager.get_connection()
            next_id = (conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM notifications"
            ).fetchone() or (0,))[0]
            conn.execute(
                "INSERT INTO notifications (id, account_id, title, body, kind, read) "
                "VALUES (?, ?, ?, ?, ?, 0)",
                (
                    next_id,
                    entity.get("account_id"),
                    entity["title"],
                    entity.get("body", ""),
                    entity.get("kind", "info"),
                ),
            )
            return {"id": next_id, **entity}
        except RepositoryError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to create notification: {e}")
            raise RepositoryError(f"Failed to create notification: {e}") from e

    def get_by_id(self, entity_id: int) -> dict[str, Any] | None:
        frag, params = self._account_scope()
        rows = self._execute_query(
            f"SELECT * FROM notifications WHERE id = ?{(' AND ' + frag) if frag else ''}",
            (entity_id, *params),
        )
        return rows[0] if rows else None

    def update(self, entity: dict[str, Any]) -> bool:
        raise NotImplementedError("Notifications are immutable; use mark_read")

    def delete(self, entity_id: int) -> bool:
        frag, params = self._account_scope()
        self._execute_query(
            f"DELETE FROM notifications WHERE id = ?{(' AND ' + frag) if frag else ''}",
            (entity_id, *params),
        )
        return True

    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[dict[str, Any]]:
        filters = dict(filters or {})
        unread_only = filters.pop("unread_only", False)
        limit = filters.pop("limit", 50)

        frag, scope_params = self._account_scope()
        where_parts = []
        params: builtins.list[Any] = []
        if frag:
            where_parts.append(frag)
            params.extend(scope_params)
        for key, value in filters.items():
            if value is not None:
                where_parts.append(f"{key} = ?")
                params.append(value)
        if unread_only:
            where_parts.append("read = 0")

        where = (" WHERE " + " AND ".join(where_parts)) if where_parts else ""
        rows = self._execute_query(
            "SELECT * FROM notifications" + where
            + " ORDER BY created_at DESC LIMIT ?",
            (*tuple(params), limit),
        )
        return rows

    def mark_read(self, notification_id: int) -> bool:
        frag, params = self._account_scope()
        self._execute_query(
            f"UPDATE notifications SET read = 1 WHERE id = ?"
            f"{(' AND ' + frag) if frag else ''}",
            (notification_id, *params),
        )
        return True

    def mark_all_read(self) -> int:
        frag, params = self._account_scope()
        rows = self._execute_query(
            "SELECT COUNT(*) AS n FROM notifications"
            + ((" WHERE read = 0 AND " + frag) if frag else " WHERE read = 0"),
            params,
        )
        count = int(rows[0]["n"]) if rows else 0
        if count:
            self._execute_query(
                "UPDATE notifications SET read = 1"
                + ((" WHERE " + frag) if frag else ""),
                params,
            )
        return count

    def unread_count(self) -> int:
        frag, params = self._account_scope()
        rows = self._execute_query(
            "SELECT COUNT(*) AS n FROM notifications"
            + ((" WHERE read = 0 AND " + frag) if frag else " WHERE read = 0"),
            params,
        )
        return int(rows[0]["n"]) if rows else 0
