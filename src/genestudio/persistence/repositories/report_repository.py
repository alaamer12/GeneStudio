"""Persistence for the reports table."""

from __future__ import annotations

import builtins
from typing import Any

from genestudio.persistence.repositories.base_repository import (
    BaseRepository,
    RepositoryError,
)


class ReportRepository(BaseRepository[dict[str, Any], int]):
    """Row access for ``reports``; rows scoped by ``account_id``."""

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
                "SELECT COALESCE(MAX(id), 0) + 1 FROM reports"
            ).fetchone() or (0,))[0]
            conn.execute(
                "INSERT INTO reports (id, account_id, title, project_id, "
                "file_path, format, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
                (
                    next_id,
                    entity.get("account_id"),
                    entity["title"],
                    entity.get("project_id"),
                    entity.get("file_path"),
                    entity.get("format"),
                ),
            )
            return {"id": next_id, **entity}
        except RepositoryError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to create report record: {e}")
            raise RepositoryError(f"Failed to create report record: {e}") from e

    def get_by_id(self, entity_id: int) -> dict[str, Any] | None:
        frag, params = self._account_scope()
        rows = self._execute_query(
            f"SELECT * FROM reports WHERE id = ?{(' AND ' + frag) if frag else ''}",
            (entity_id, *params),
        )
        return rows[0] if rows else None

    def update(self, entity: dict[str, Any]) -> bool:
        raise NotImplementedError("Reports are immutable records")

    def delete(self, entity_id: int) -> bool:
        frag, params = self._account_scope()
        self._execute_query(
            f"DELETE FROM reports WHERE id = ?{(' AND ' + frag) if frag else ''}",
            (entity_id, *params),
        )
        return True

    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[dict[str, Any]]:
        filters = dict(filters or {})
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

        where = (" WHERE " + " AND ".join(where_parts)) if where_parts else ""
        return self._execute_query(
            "SELECT * FROM reports" + where + " ORDER BY created_at DESC LIMIT ?",
            (*tuple(params), limit),
        )
