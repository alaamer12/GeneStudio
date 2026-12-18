"""DuckDB persistence: manager, repositories, migrations."""

from .db_manager import DatabaseError, DatabaseManager

__all__ = ["DatabaseError", "DatabaseManager"]
