"""Auth dialogs: sign in/up, change password, recovery reset."""

from typing import Any

import customtkinter as ctk

from genestudio.ui.components.modals import Modal
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.account_viewmodel import AccountViewModel


class _AuthForm(Modal):
    """Base form: message label + result label + button row."""

    WIDTH = 420
    HEIGHT = 340

    def __init__(self, parent: Any, title: str, viewmodel: AccountViewModel) -> None:
        super().__init__(parent, title, self.WIDTH, self.HEIGHT)
        self.viewmodel = viewmodel
        self.result_label = ctk.CTkLabel(
            self.content_frame, text="", text_color="red", wraplength=380
        )
        self.result_label.pack(pady=(10, 0))

    def _show_error(self, msg: str) -> None:
        self.result_label.configure(text=msg)

    def _clear_error(self) -> None:
        self.result_label.configure(text="")

    def _entry(self, placeholder: str, show: str | None = None) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(
            self.content_frame, placeholder_text=placeholder, show=show, width=340
        )
        entry.pack(pady=6)
        return entry

    def _button_row(self, primary_text: str, primary_cmd: Any) -> None:
        frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        frame.pack(pady=12)
        ctk.CTkButton(frame, text="Cancel", fg_color="gray",
                      command=self.close).pack(side="left", padx=5)
        ctk.CTkButton(frame, text=primary_text,
                      command=primary_cmd).pack(side="left", padx=5)


class SignInDialog(_AuthForm):
    """Username + password sign-in."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel,
                 on_success: Any = None, allow_switch: bool = False) -> None:
        super().__init__(parent, "Sign In", viewmodel)
        self.on_success = on_success

        self.username_entry = self._entry("Username")
        self.password_entry = self._entry("Password", show="•")
        self.password_entry.bind("<Return>", lambda e: self._submit())
        self._button_row("Sign In", self._submit)
        if allow_switch:
            ctk.CTkButton(
                self.content_frame, text="Forgot password? Use a recovery code",
                fg_color="transparent", text_color="gray",
                command=lambda: self._open_recovery(),
            ).pack(pady=(0, 5))
        self.username_entry.focus_set()

    def _submit(self) -> None:
        self._clear_error()
        ok, msg = self.viewmodel.sign_in(
            self.username_entry.get(), self.password_entry.get()
        )
        if ok:
            self.close()
            if self.on_success:
                self.on_success()
        else:
            self._show_error(msg)
            self.password_entry.delete(0, "end")

    def _open_recovery(self) -> None:
        self.close()
        RecoveryResetDialog(self.master, self.viewmodel)


class SignUpDialog(_AuthForm):
    """Create a new local account."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel, on_success: Any = None) -> None:
        super().__init__(parent, "Create Account", viewmodel)
        self.on_success = on_success

        self.username_entry = self._entry("Username")
        self.display_entry = self._entry("Display name (optional)")
        self.password_entry = self._entry("Password (min 8 chars)", show="•")
        self.confirm_entry = self._entry("Confirm password", show="•")
        self.confirm_entry.bind("<Return>", lambda e: self._submit())
        self._button_row("Create Account", self._submit)
        self.username_entry.focus_set()

    def _submit(self) -> None:
        self._clear_error()
        password = self.password_entry.get()
        if password != self.confirm_entry.get():
            self._show_error("Passwords do not match")
            return
        ok, msg = self.viewmodel.sign_up(
            self.username_entry.get(), password, self.display_entry.get()
        )
        if ok:
            self.close()
            if self.on_success:
                self.on_success()
        else:
            self._show_error(msg)


class SwitchAccountDialog(_AuthForm):
    """Re-authenticate as another local account (fast switcher, FR-7.3)."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel, username: str,
                 on_success: Any = None) -> None:
        super().__init__(parent, f"Switch to {username}", viewmodel)
        self.username = username
        self.on_success = on_success
        self.password_entry = self._entry("Password", show="•")
        self.password_entry.bind("<Return>", lambda e: self._submit())
        self._button_row("Switch", self._submit)
        self.password_entry.focus_set()

    def _submit(self) -> None:
        self._clear_error()
        ok, msg = self.viewmodel.switch_account(self.username,
                                                self.password_entry.get())
        if ok:
            self.close()
            if self.on_success:
                self.on_success()
        else:
            self._show_error(msg)
            self.password_entry.delete(0, "end")


class ChangePasswordDialog(_AuthForm):
    """Change the signed-in account's password."""

    HEIGHT = 320

    def __init__(self, parent: Any, viewmodel: AccountViewModel) -> None:
        super().__init__(parent, "Change Password", viewmodel)
        self.current_entry = self._entry("Current password", show="•")
        self.new_entry = self._entry("New password (min 8 chars)", show="•")
        self.confirm_entry = self._entry("Confirm new password", show="•")
        self.confirm_entry.bind("<Return>", lambda e: self._submit())
        self._button_row("Change Password", self._submit)
        self.current_entry.focus_set()

    def _submit(self) -> None:
        self._clear_error()
        if self.new_entry.get() != self.confirm_entry.get():
            self._show_error("New passwords do not match")
            return
        ok, msg = self.viewmodel.change_password(
            self.current_entry.get(), self.new_entry.get()
        )
        if ok:
            self.close()
        else:
            self._show_error(msg)


class RecoveryCodesDialog(Modal):
    """Issue fresh recovery codes and display them once."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel) -> None:
        super().__init__(parent, "Recovery Codes", 460, 380)
        ok, result = viewmodel.generate_recovery_codes()
        if not ok:
            ctk.CTkLabel(self.content_frame, text=str(result),
                         text_color="red").pack(pady=20)
            return
        ctk.CTkLabel(
            self.content_frame,
            text="Save these codes in a safe place. Each can be used once "
                 "to reset your password. They will not be shown again.",
            wraplength=420, font=get_font("default", size=11),
        ).pack(pady=(10, 10))
        codes_frame = ctk.CTkScrollableFrame(self.content_frame, height=200)
        codes_frame.pack(fill="both", expand=True)
        for code in result:
            ctk.CTkLabel(codes_frame, text=code,
                         font=get_font("monospace", size=13)).pack(anchor="w", padx=10, pady=2)
        ctk.CTkButton(self.content_frame, text="I have saved them",
                      command=self.close).pack(pady=10)


class RecoveryResetDialog(_AuthForm):
    """Reset a forgotten password using a recovery code."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel) -> None:
        super().__init__(parent, "Reset Password", viewmodel)
        self.username_entry = self._entry("Username")
        self.code_entry = self._entry("Recovery code")
        self.password_entry = self._entry("New password (min 8 chars)", show="•")
        self.confirm_entry = self._entry("Confirm new password", show="•")
        self.confirm_entry.bind("<Return>", lambda e: self._submit())
        self._button_row("Reset Password", self._submit)
        self.username_entry.focus_set()

    def _submit(self) -> None:
        self._clear_error()
        if self.password_entry.get() != self.confirm_entry.get():
            self._show_error("Passwords do not match")
            return
        ok, msg = self.viewmodel.reset_password(
            self.username_entry.get(), self.code_entry.get(),
            self.password_entry.get(),
        )
        if ok:
            self.close()
        else:
            self._show_error(msg)
