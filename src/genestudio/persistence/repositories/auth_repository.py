"""Persistence for accounts, recovery codes, and the auth audit log.

Dumb store: row<->model mapping and parameterized SQL only. All
authentication policy (lockout, hashing, claim rules) lives in
``auth/`` + ``services/account_service.py``.
"""

from __future__ import annotations

import builtins
import contextlib
from datetime import datetime
from typing import Any

from genestudio.domain.account_model import Account
from genestudio.persistence.repositories.base_repository import (
    BaseRepository,
    RepositoryError,
)
from genestudio.types.brands import (
    AccountId,
    make_account_id,
    parse_display_name,
)


class AuthRepository(BaseRepository[Account, AccountId]):
    """Row access for the ``accounts``, ``recovery_codes`` and
    ``auth_audit_log`` tables."""

    # -- accounts ---------------------------------------------------------

    def create(self, account: Account) -> Account:
        try:
            account.validate()
            conn = self.db_manager.get_connection()
            next_id = (conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM accounts"
            ).fetchone() or (0,))[0]
            self._execute_query(
                """
                INSERT INTO accounts
                    (id, username, password_hash, display_name, status,
                     failed_attempts, locked_until, created_at, last_login_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    next_id,
                    account.username,
                    account.password_hash,
                    account.display_name,
                    account.status,
                    account.failed_attempts,
                    account.locked_until,
                    account.created_at or datetime.now(),
                    account.last_login_at,
                ),
            )
            rows = self._execute_query(
                "SELECT * FROM accounts WHERE username = ?", (account.username,)
            )
            return self._row_to_account(rows[0])
        except RepositoryError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to create account: {e}")
            raise RepositoryError(f"Failed to create account: {e}") from e

    def get_by_id(self, entity_id: AccountId) -> Account | None:
        rows = self._execute_query(
            "SELECT * FROM accounts WHERE id = ?", (entity_id,)
        )
        return self._row_to_account(rows[0]) if rows else None

    def get_by_username(self, username: str) -> Account | None:
        rows = self._execute_query(
            "SELECT * FROM accounts WHERE username = ?", (username.strip(),)
        )
        return self._row_to_account(rows[0]) if rows else None

    def update(self, account: Account) -> bool:
        try:
            account.validate()
            self._execute_query(
                """
                UPDATE accounts
                SET password_hash = ?, display_name = ?, status = ?,
                    failed_attempts = ?, locked_until = ?, last_login_at = ?
                WHERE id = ?
                """,
                (
                    account.password_hash,
                    account.display_name,
                    account.status,
                    account.failed_attempts,
                    account.locked_until,
                    account.last_login_at,
                    account.id,
                ),
            )
            return True
        except RepositoryError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to update account {account.id}: {e}")
            raise RepositoryError(f"Failed to update account: {e}") from e

    def delete(self, entity_id: AccountId) -> bool:
        self._execute_query("DELETE FROM accounts WHERE id = ?", (entity_id,))
        return True

    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[Account]:
        rows = self._execute_query("SELECT * FROM accounts ORDER BY username")
        return [self._row_to_account(r) for r in rows]

    def count(self, filters: dict[str, Any] | None = None) -> int:
        rows = self._execute_query("SELECT COUNT(*) AS n FROM accounts")
        return int(rows[0]["n"]) if rows else 0

    # -- recovery codes -----------------------------------------------------

    def add_recovery_codes(self, account_id: AccountId, code_hashes: builtins.list[str]) -> None:
        conn = self.db_manager.get_connection()
        for code_hash in code_hashes:
            next_id = (conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM recovery_codes"
            ).fetchone() or (0,))[0]
            conn.execute(
                "INSERT INTO recovery_codes (id, account_id, code_hash) "
                "VALUES (?, ?, ?)",
                (next_id, account_id, code_hash),
            )

    def get_unused_recovery_hashes(self, account_id: AccountId) -> builtins.list[str]:
        rows = self._execute_query(
            "SELECT code_hash FROM recovery_codes "
            "WHERE account_id = ? AND used = 0",
            (account_id,),
        )
        return [r["code_hash"] for r in rows]

    def mark_recovery_code_used(self, code_hash: str) -> bool:
        rows = self._execute_query(
            "SELECT id FROM recovery_codes WHERE code_hash = ? AND used = 0",
            (code_hash,),
        )
        if not rows:
            return False
        self._execute_query(
            "UPDATE recovery_codes SET used = 1 WHERE id = ?", (rows[0]["id"],)
        )
        return True

    def delete_recovery_codes(self, account_id: AccountId) -> None:
        self._execute_query(
            "DELETE FROM recovery_codes WHERE account_id = ?", (account_id,)
        )

    # -- audit log ----------------------------------------------------------

    def log_auth_event(
        self,
        account_id: AccountId | None,
        action: str,
        detail: str,
        success: bool,
    ) -> None:
        conn = self.db_manager.get_connection()
        next_id = (conn.execute(
            "SELECT COALESCE(MAX(id), 0) + 1 FROM auth_audit_log"
        ).fetchone() or (0,))[0]
        self._execute_query(
            "INSERT INTO auth_audit_log (id, account_id, action, detail, success) "
            "VALUES (?, ?, ?, ?, ?)",
            (next_id, account_id, action, detail[:500], 1 if success else 0),
        )

    def get_auth_events(self, account_id: AccountId | None = None, limit: int = 100) -> builtins.list[dict[str, Any]]:
        if account_id is None:
            rows = self._execute_query(
                "SELECT * FROM auth_audit_log ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            )
        else:
            rows = self._execute_query(
                "SELECT * FROM auth_audit_log WHERE account_id = ? "
                "ORDER BY timestamp DESC LIMIT ?",
                (account_id, limit),
            )
        return rows

    # -- legacy claim --------------------------------------------------------

    def claim_unowned_rows(self, account_id: AccountId) -> dict[str, int]:
        """Assign all ``owner_account_id IS NULL`` rows to ``account_id``.

        Runs inside a transaction; returns per-table claimed counts.
        Called once by the first account ever created (SRS FR-7.7).
        """
        tables = ("projects", "sequences", "analyses", "activity_log")
        counts: dict[str, int] = {}

        def _claim(table: str) -> None:
            conn = self.db_manager.get_connection()
            before = (conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE owner_account_id IS NULL"
            ).fetchone() or (0,))[0]
            conn.execute(
                f"UPDATE {table} SET owner_account_id = ? "
                "WHERE owner_account_id IS NULL",
                (account_id,),
            )
            counts[table] = int(before)

        try:
            conn = self.db_manager.get_connection()
            conn.execute("BEGIN TRANSACTION")
            for table in tables:
                _claim(table)
            conn.execute("COMMIT")
        except Exception:
            with contextlib.suppress(Exception):
                self.db_manager.get_connection().execute("ROLLBACK")
            raise
        return counts

    # -- helpers --------------------------------------------------------------

    @staticmethod
    def _row_to_account(row: dict[str, Any]) -> Account:
        return Account(
            id=make_account_id(row["id"]),
            username=row["username"],
            password_hash=row["password_hash"],
            display_name=parse_display_name(str(row.get("display_name") or "")),
            status=row["status"],
            failed_attempts=row["failed_attempts"],
            locked_until=row.get("locked_until"),
            created_at=row.get("created_at"),
            last_login_at=row.get("last_login_at"),
        )
