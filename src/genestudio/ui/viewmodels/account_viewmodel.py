"""ViewModel bridging the account service and session to the UI."""

from typing import Any

from genestudio.domain.account_model import Account
from genestudio.services.account_service import AccountService
from genestudio.services.notification_service import NotificationService
from genestudio.services.session import SessionContext, get_session
from genestudio.ui.viewmodels.base_viewmodel import BaseViewModel


class AccountViewModel(BaseViewModel):
    """Exposes sign-in state and account actions to shell components."""

    def __init__(self, service: AccountService | None = None,
                 session: SessionContext | None = None) -> None:
        super().__init__()
        self._service = service or AccountService()
        self._session = session or get_session()
        self._notifications = NotificationService()
        self._session.add_observer(self._on_session_change)
        self._sync_state()

    # -- state -----------------------------------------------------------------

    def _initialize_state(self) -> None:
        super()._initialize_state()
        self._state.update({
            "signed_in": False,
            "account": None,
            "display_name": "Guest",
            "locked": False,
            "accounts": [],
            "error": None,
            "notice": None,
        })

    def _sync_state(self) -> None:
        account = self._session.account
        self.update_state("signed_in", account is not None, notify=False)
        self.update_state("locked", self._session.is_locked, notify=False)
        self.update_state(
            "display_name",
            account.display_name or account.username if account else "Guest",
            notify=False,
        )
        self.update_state(
            "account", account.to_public_dict() if account else None, notify=False
        )
        self.update_state("accounts", self._safe_accounts(), notify=False)
        self.notify_observers()

    def _safe_accounts(self) -> list[dict[str, Any]]:
        try:
            return [a.to_public_dict() for a in self._service.list_accounts()]
        except Exception:
            return []

    def _on_session_change(self, key: str, value: Any) -> None:
        self._sync_state()

    # -- actions -----------------------------------------------------------------

    def sign_up(self, username: str, password: str,
                display_name: str = "") -> tuple[bool, str]:
        ok, result = self._service.sign_up(username, password, display_name)
        if ok and isinstance(result, Account):
            self.update_state("notice", f"Welcome, {result.display_name}")
        else:
            self.update_state("error", str(result))
        return ok, "" if ok else str(result)

    def sign_in(self, username: str, password: str) -> tuple[bool, str]:
        ok, result = self._service.sign_in(username, password)
        if ok and isinstance(result, Account):
            self._notifications.notify(
                "Signed in", f"Welcome back, {result.display_name}", "success"
            )
        else:
            self.update_state("error", str(result))
        return ok, "" if ok else str(result)

    def sign_out(self) -> None:
        self._service.sign_out()
        self.update_state("notice", "Signed out")

    def lock(self) -> None:
        self._service.lock()
        self._notifications.notify("Session locked", "Unlock to continue", "info")

    def unlock(self, password: str) -> tuple[bool, str]:
        ok, msg = self._service.unlock(password)
        if not ok:
            self.update_state("error", msg)
        return ok, msg

    def change_password(self, current: str, new: str) -> tuple[bool, str]:
        account = self._session.account
        if account is None or account.id is None:
            return False, "Not signed in"
        return self._service.change_password(account.id, current, new)

    def generate_recovery_codes(self) -> tuple[bool, list[str] | str]:
        account = self._session.account
        if account is None or account.id is None:
            return False, "Not signed in"
        return self._service.generate_recovery_codes(account.id)

    def reset_password(self, username: str, code: str,
                       new_password: str) -> tuple[bool, str]:
        return self._service.reset_password_with_code(username, code, new_password)

    def switch_account(self, username: str, password: str) -> tuple[bool, str]:
        ok, result = self._service.switch_account(username, password)
        return ok, "" if ok else str(result)

    def clear_messages(self) -> None:
        self.update_state("error", None)
        self.update_state("notice", None)
