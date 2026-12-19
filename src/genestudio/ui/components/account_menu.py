"""Account dropdown menu anchored to the header profile button."""

from typing import Any

import customtkinter as ctk

from genestudio.ui.components.auth_dialog import (
    ChangePasswordDialog,
    RecoveryCodesDialog,
    SignInDialog,
    SignUpDialog,
    SwitchAccountDialog,
)
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.account_viewmodel import AccountViewModel


class AccountMenu:
    """Popup menu shown from the 👤 button; content depends on session state."""

    def __init__(self, parent: ctk.CTkFrame, viewmodel: AccountViewModel,
                 on_account_changed: Any = None) -> None:
        self.parent = parent
        self.viewmodel = viewmodel
        self.on_account_changed = on_account_changed
        self._menu: ctk.CTkFrame | None = None
        viewmodel.add_observer(self._on_state_change)

    # -- open/close ------------------------------------------------------------

    def toggle(self, anchor_x: int, anchor_y: int) -> None:
        if self._menu is not None:
            self._close()
            return
        self._open(anchor_x, anchor_y)

    def _open(self, x: int, y: int) -> None:
        # Parent to the toplevel, not the header: native child windows clip to
        # their parent, so a menu placed inside the 58px header would be
        # clipped invisible. x/y arrive header-relative; convert to
        # toplevel-relative coordinates.
        top = self.parent.winfo_toplevel()
        dx = self.parent.winfo_rootx() - top.winfo_rootx()
        dy = self.parent.winfo_rooty() - top.winfo_rooty()
        self._menu = ctk.CTkFrame(top, width=240, corner_radius=8)
        self._menu.place(x=x + dx, y=y + dy)
        self._menu.lift()
        self._populate()
        # Close when clicking elsewhere. bind_all is only legal on the Tk
        # root, not on frames, and Tk cannot remove a single bind_all funcid -
        # so bind once and let the handlers no-op while the menu is closed.
        if getattr(self, "_click_id", None) is None:
            root = self.parent.winfo_toplevel()
            self._click_id = root.bind_all("<Button-1>", self._outside_click, add="+")
            self._esc_id = root.bind_all("<Escape>", lambda e: self._close(), add="+")

    def _close(self) -> None:
        if self._menu is not None:
            self._menu.destroy()
            self._menu = None

    def _outside_click(self, event: Any) -> None:
        if self._menu is None:
            return
        x, y = event.x_root, event.y_root
        wx = self._menu.winfo_rootx()
        wy = self._menu.winfo_rooty()
        ww, wh = self._menu.winfo_width(), self._menu.winfo_height()
        if not (wx <= x <= wx + ww and wy <= y <= wy + wh):
            self._close()

    def _on_state_change(self, key: str, value: Any) -> None:
        if self._menu is not None and key in ("signed_in", "account", "locked"):
            self._populate()

    # -- content ---------------------------------------------------------------

    def _populate(self) -> None:
        if self._menu is None:
            return
        for child in self._menu.winfo_children():
            child.destroy()

        signed_in = self.viewmodel.get_state("signed_in")
        if signed_in:
            self._signed_in_content()
        else:
            self._signed_out_content()

    def _item(self, text: str, command: Any) -> None:
        assert self._menu is not None
        btn = ctk.CTkButton(
            self._menu, text=text, anchor="w", fg_color="transparent",
            text_color=("gray10", "gray90"), hover_color=("gray80", "gray25"),
            command=command,
        )
        btn.pack(fill="x", padx=6, pady=2)

    def _signed_out_content(self) -> None:
        ctk.CTkLabel(self._menu, text="Not signed in",
                     font=get_font("default", weight="bold", size=12)).pack(pady=(10, 4))
        has_accounts = bool(self.viewmodel.get_state("accounts"))
        self._item("Sign In…", lambda: self._dialog(SignInDialog))
        self._item("Create Account…", lambda: self._dialog(SignUpDialog))
        if has_accounts:
            self._item("Reset Password…", self._open_recovery_reset)

    def _signed_in_content(self) -> None:
        name = self.viewmodel.get_state("display_name")
        ctk.CTkLabel(self._menu, text=name,
                     font=get_font("default", weight="bold", size=13)).pack(pady=(10, 2))
        ctk.CTkLabel(self._menu, text="Signed in",
                     text_color="gray").pack(pady=(0, 6))

        accounts = self.viewmodel.get_state("accounts", [])
        other = [a for a in accounts
                 if a["username"] != self.viewmodel.get_state("account", {})
                 .get("username")]
        if other:
            ctk.CTkLabel(self._menu, text="Switch account:",
                         anchor="w").pack(fill="x", padx=12, pady=(4, 0))
            for account in other:
                label = account["display_name"] or account["username"]
                self._item(
                    label,
                    lambda a=account: self._switch_account(a),
                )

        self._item("Lock", self._lock)
        self._item("Change Password…",
                   lambda: self._dialog(ChangePasswordDialog))
        self._item("Recovery Codes…",
                   lambda: self._dialog(RecoveryCodesDialog))
        self._item("Sign Out", self._sign_out)

    # -- actions ---------------------------------------------------------------

    def _dialog(self, dialog_cls: Any) -> None:
        self._close()
        kwargs = {}
        if dialog_cls in (SignInDialog, SignUpDialog):
            kwargs["on_success"] = self._notify_changed
        dialog_cls(self.parent.winfo_toplevel(), self.viewmodel, **kwargs)

    def _open_recovery_reset(self) -> None:
        from genestudio.ui.components.auth_dialog import RecoveryResetDialog
        self._close()
        RecoveryResetDialog(self.parent.winfo_toplevel(), self.viewmodel)

    def _switch_account(self, account: dict[str, Any]) -> None:
        self._close()
        SwitchAccountDialog(
            self.parent.winfo_toplevel(), self.viewmodel,
            account["username"], on_success=self._notify_changed,
        )

    def _lock(self) -> None:
        self.viewmodel.lock()
        self._close()

    def _sign_out(self) -> None:
        self.viewmodel.sign_out()
        self._close()
        self._notify_changed()

    def _notify_changed(self) -> None:
        if self.on_account_changed:
            self.on_account_changed()
