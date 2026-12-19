"""Database manager for GeneStudio Pro using DuckDB."""

import atexit
import logging
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb

from genestudio.domain.error_handling import DatabaseError as DatabaseError
from genestudio.domain.error_handling import (
    ErrorContext,
    get_error_handler,
)


class DatabaseManager:
    """Manages DuckDB connections and schema operations."""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls) -> Any:
        """Singleton pattern for database manager."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize database manager."""
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True
        
        # Use platform-specific directory
        from genestudio.platform.platform_dirs import get_database_dir
        db_dir = get_database_dir()
        self.db_path = db_dir / "genestudio.db"
        
        self._connection_pool: dict[int, duckdb.DuckDBPyConnection] = {}
        self._pool_lock = threading.Lock()
        self.logger = logging.getLogger(__name__)
        
        # Initialize schema on first run
        self.run_migrations()
        atexit.register(self.close_all_connections)

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Get a database connection from the pool."""
        thread_id = threading.get_ident()
        
        with self._pool_lock:
            if thread_id not in self._connection_pool:
                try:
                    conn = duckdb.connect(str(self.db_path))
                    self._connection_pool[thread_id] = conn
                    self.logger.debug(f"Created new connection for thread {thread_id}")
                except Exception as e:
                    self.logger.error(f"Failed to create database connection: {e}")
                    raise DatabaseError(f"Failed to connect to database: {e}") from e
            
            return self._connection_pool[thread_id]
    
    def execute_query(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        """Execute a query and return results as list of dictionaries."""
        context = ErrorContext(
            operation="database_query",
            component="DatabaseManager",
            additional_data={'query': query[:100]}  # Truncate long queries
        )
        
        try:
            conn = self.get_connection()
            result = conn.execute(query, params).fetchall()
            
            # Get column names
            columns = [desc[0] for desc in conn.description] if conn.description else []
            
            # Convert to list of dictionaries
            return [dict(zip(columns, row, strict=False)) for row in result]
            
        except Exception as e:
            self.logger.error(f"Query execution failed: {query}, params: {params}, error: {e}")
            
            db_error = DatabaseError(
                f"Query execution failed: {e}",
                query=query[:100],  # Truncate for logging
                context=context,
                cause=e
            )
            
            get_error_handler().handle_error(db_error, context, suppress=False)
            raise db_error from e
    
    def execute_transaction(self, operations: list[Callable[..., Any]]) -> bool:
        """Execute multiple operations in a transaction."""
        conn = self.get_connection()
        try:
            conn.begin()
            
            for operation in operations:
                operation(conn)
            
            conn.commit()
            self.logger.debug(f"Transaction completed successfully with {len(operations)} operations")
            return True
            
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Transaction failed, rolled back: {e}")
            raise DatabaseError(f"Transaction failed: {e}")     from e

    def initialize_schema(self) -> None:
        """Deprecated alias - schema is managed by run_migrations()."""
        self.run_migrations()

    def run_migrations(self) -> None:
        """Apply pending schema migrations in order.

        Takes a pre-migration backup snapshot before applying any pending
        migration; aborts startup if the backup fails.
        """
        from genestudio.persistence import migrations

        conn = self.get_connection()
        pending = [
            (v, n) for v, n in migrations.available_migrations()
            if v not in migrations.applied_versions(conn)
        ]

        if pending:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_file = self.db_path.with_name(f"{self.db_path.stem}.bak-{stamp}{self.db_path.suffix}")
            backup_dir = self.db_path.with_name(f"{self.db_path.stem}.bak-{stamp}")
            try:
                # Preferred: byte-level snapshot. Works when the OS allows
                # reading the open DB file (fails on Windows exclusive locks).
                conn.execute("CHECKPOINT")
                import shutil
                shutil.copy2(self.db_path, backup_file)
                self.logger.info(f"Pre-migration backup written to {backup_file}")
            except Exception as copy_err:
                # Fallback: DuckDB-native parquet export snapshot.
                try:
                    backup_dir.mkdir(parents=True, exist_ok=True)
                    conn.execute(
                        f"EXPORT DATABASE '{backup_dir.as_posix()}' (FORMAT PARQUET)"
                    )
                    self.logger.info(
                        f"Pre-migration backup (parquet export) written to {backup_dir} "
                        f"(file copy unavailable: {copy_err})"
                    )
                except Exception as e:
                    self.logger.error(f"Pre-migration backup failed: {e}")
                    raise DatabaseError(f"Pre-migration backup failed, aborting: {e}") from e

        try:
            applied = migrations.run_migrations(conn)
            if applied:
                self.logger.info(f"Applied migrations: {applied}")
            else:
                self.logger.info("Database schema is up to date")
        except Exception as e:
            self.logger.error(f"Migration failed: {e}")
            raise DatabaseError(f"Schema migration failed: {e}") from e

    def shutdown(self) -> None:
        """Close all pooled connections (idempotent)."""
        self.close_all_connections()

    @classmethod
    def shutdown_if_initialized(cls) -> None:
        """Shutdown only if the singleton was ever created (safe at exit)."""
        if cls._instance is not None:
            cls._instance.shutdown()

    def backup_database(self, filepath: str) -> bool:
        """Create a backup of the database."""
        try:
            conn = self.get_connection()
            backup_path = Path(filepath)
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            
            conn.execute(f"EXPORT DATABASE '{backup_path.parent}' (FORMAT PARQUET)")
            self.logger.info(f"Database backup created at {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Database backup failed: {e}")
            return False
    
    def close_all_connections(self) -> None:
        """Close all connections in the pool."""
        with self._pool_lock:
            for thread_id, conn in self._connection_pool.items():
                try:
                    conn.close()
                    self.logger.debug(f"Closed connection for thread {thread_id}")
                except Exception as e:
                    self.logger.warning(f"Error closing connection for thread {thread_id}: {e}")
            
            self._connection_pool.clear()


# DatabaseError is imported from genestudio.domain.error_handling - no need to redefine