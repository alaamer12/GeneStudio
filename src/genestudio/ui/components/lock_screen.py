"""Lock screen overlay - covers the main window until unlocked (FR-7.5)."""

from typing import Any

import customtkinter as ctk

from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.account_viewmodel import AccountViewModel


class LockScreen(ctk.CTkFrame):
    """Full-window overlay shown while the session is locked."""

    def __init__(self, parent: Any, viewmodel: AccountViewModel) -> None:
        super().__init__(parent, fg_color=("gray92", "gray14"))
        self.viewmodel = viewmodel
        self._build()

    def _build(self) -> None:
        card = ctk.CTkFrame(self, corner_radius=12)
        card.place(relx=0.5, rely=0.5, anchor="center")

        name = self.viewmodel.get_state("display_name", "Account")
        ctk.CTkLabel(card, text="🔒", font=get_font("default", size=40)).pack(pady=(20, 4))
        ctk.CTkLabel(card, text=f"{name} is locked",
                     font=get_font("default", weight="bold", size=16)).pack()
        ctk.CTkLabel(card, text="Enter your password to continue",
                     text_color="gray").pack(pady=(0, 12))

        self.password_entry = ctk.CTkEntry(
            card, placeholder_text="Password", show="•", width=260
        )
        self.password_entry.pack(pady=4)
        self.password_entry.bind("<Return>", lambda e: self._unlock())

        self.error_label = ctk.CTkLabel(card, text="", text_color="red")
        self.error_label.pack()

        ctk.CTkButton(card, text="Unlock", width=260,
                      command=self._unlock).pack(pady=10)
        ctk.CTkButton(card, text="Sign out instead", fg_color="transparent",
                      text_color="gray", width=260,
                      command=self._sign_out).pack(pady=(0, 16))
        self.password_entry.focus_set()

    def _unlock(self) -> None:
        ok, msg = self.viewmodel.unlock(self.password_entry.get())
        if ok:
            self.destroy()
        else:
            self.error_label.configure(text=msg)
            self.password_entry.delete(0, "end")

    def _sign_out(self) -> None:
        self.viewmodel.sign_out()
        self.destroy()
