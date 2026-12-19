"""DuckDB persistence: manager, repositories, migrations."""

from .db_manager import DatabaseError as DatabaseError
from .db_manager import DatabaseManager

__all__ = ["DatabaseError", "DatabaseManager"]
