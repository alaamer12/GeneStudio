"""Base repository abstract class with CRUD interface."""

import builtins
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, Generic, TypeVar

from genestudio.domain.error_handling import (
    DatabaseError,
    ErrorCategory,
    ErrorSeverity,
    GeneStudioError,
)
from genestudio.persistence.db_manager import DatabaseManager
from genestudio.types.brands import AccountId

T = TypeVar('T')
IdT = TypeVar('IdT')  # entity id brand (ProjectId, SequenceId, ...)


class BaseRepository(ABC, Generic[T, IdT]):
    """Abstract base class for all repositories."""

    def __init__(self, account_id: AccountId | None = None) -> None:
        """Initialize repository with database manager.

        ``account_id`` scopes all queries to one account's rows once auth
        lands (WS-2). ``None`` = unscoped/legacy mode: rows with
        ``owner_account_id IS NULL`` (pre-auth data) remain visible to all.
        """
        self.db_manager = DatabaseManager()
        self.account_id = account_id
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def _account_scope(self, alias: str = "") -> tuple[str, tuple[Any, ...]]:
        """Return SQL fragment + params scoping rows to this account.

        Includes legacy NULL-owner rows so pre-auth data stays reachable
        until the WS-2 claim migration assigns ownership.
        """
        prefix = f"{alias}." if alias else ""
        if self.account_id is None:
            return "", ()
        return (
            f"({prefix}owner_account_id = ? OR {prefix}owner_account_id IS NULL)",
            (self.account_id,),
        )

    def _scope_and(self, alias: str = "") -> tuple[str, tuple[Any, ...]]:
        """`` AND (<scope>)`` fragment + params for appending to a WHERE clause.

        Returns ``("", ())`` when the repository is unscoped (legacy mode).
        """
        fragment, params = self._account_scope(alias)
        if not fragment:
            return "", ()
        return f" AND ({fragment})", params

    def _merge_scope(
        self, where_clause: str, params: tuple[Any, ...]
    ) -> tuple[str, tuple[Any, ...]]:
        """Merge the account scope into an existing WHERE clause + params.

        ``where_clause`` is either ``""`` or starts with ``" WHERE "``
        (as produced by ``_build_where_clause``). Unscoped repositories
        get their inputs back unchanged.
        """
        fragment, scope_params = self._account_scope()
        if not fragment:
            return where_clause, params
        if where_clause:
            return where_clause + " AND " + fragment, params + scope_params
        return " WHERE " + fragment, scope_params
    
    @abstractmethod
    def create(self, entity: T) -> T:
        """Create a new entity."""
        pass
    
    @abstractmethod
    def get_by_id(self, entity_id: IdT) -> T | None:
        """Get entity by ID."""
        pass

    @abstractmethod
    def update(self, entity: T) -> bool:
        """Update an existing entity."""
        pass

    @abstractmethod
    def delete(self, entity_id: IdT) -> bool:
        """Delete an entity by ID."""
        pass

    @abstractmethod
    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[T]:
        """List entities with optional filters."""
        pass

    def exists(self, entity_id: IdT) -> bool:
        """Check if entity exists."""
        try:
            entity = self.get_by_id(entity_id)
            return entity is not None
        except Exception as e:
            self.logger.error(f"Error checking entity existence: {e}")
            return False
    
    def count(self, filters: dict[str, Any] | None = None) -> int:
        """Count entities with optional filters."""
        try:
            entities = self.list(filters)
            return len(entities)
        except Exception as e:
            self.logger.error(f"Error counting entities: {e}")
            return 0
    
    def _execute_query(self, query: str, params: tuple[Any, ...] = ()) -> builtins.list[dict[str, Any]]:
        """Execute a database query safely."""
        try:
            return self.db_manager.execute_query(query, params)
        except DatabaseError as e:
            self.logger.error(f"Database query failed: {query}, params: {params}, error: {e}")
            raise RepositoryError(f"Database operation failed: {e}") from e
        except Exception as e:
            self.logger.error(f"Unexpected error in query: {query}, params: {params}, error: {e}")
            raise RepositoryError(f"Unexpected database error: {e}") from e
    
    def _execute_transaction(self, operations: builtins.list[Callable[..., Any]]) -> bool:
        """Execute multiple operations in a transaction."""
        try:
            return self.db_manager.execute_transaction(operations)
        except DatabaseError as e:
            self.logger.error(f"Transaction failed: {e}")
            raise RepositoryError(f"Transaction failed: {e}") from e
        except Exception as e:
            self.logger.error(f"Unexpected error in transaction: {e}")
            raise RepositoryError(f"Unexpected transaction error: {e}") from e
    
    def _build_where_clause(self, filters: dict[str, Any] | None) -> tuple[str, tuple[Any, ...]]:
        """Build WHERE clause from filters."""
        if not filters:
            return "", ()
        
        conditions = []
        params = []
        
        for key, value in filters.items():
            if value is not None:
                conditions.append(f"{key} = ?")
                params.append(value)
        
        if conditions:
            where_clause = " WHERE " + " AND ".join(conditions)
            return where_clause, tuple(params)
        
        return "", ()
    
    def _build_order_clause(self, order_by: str | None = None, order_desc: bool = False) -> str:
        """Build ORDER BY clause."""
        if not order_by:
            return ""
        
        direction = "DESC" if order_desc else "ASC"
        return f" ORDER BY {order_by} {direction}"
    
    def _build_limit_clause(self, limit: int | None = None, offset: int | None = None) -> str:
        """Build LIMIT clause."""
        if limit is None:
            return ""
        
        clause = f" LIMIT {limit}"
        if offset is not None:
            clause += f" OFFSET {offset}"
        
        return clause


class RepositoryError(GeneStudioError):
    """Persistence-boundary failure. Wraps driver/SQL errors with ``cause``.

    Part of the single ``GeneStudioError`` tree (error-architecture §1):
    repositories raise this, services translate it into ``tuple[bool, ...]``.
    """

    code = "DB-002"

    def __init__(self, message: str, **kwargs: Any) -> None:
        kwargs.setdefault("category", ErrorCategory.DATABASE)
        kwargs.setdefault("severity", ErrorSeverity.HIGH)
        super().__init__(message, **kwargs)