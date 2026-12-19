"""Help page - searchable topics, shortcuts, and diagnostics."""

from typing import Any

import customtkinter as ctk

from genestudio.ui.components import SecondaryButton, show_info
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.help_viewmodel import HelpViewModel


class HelpPage(ctk.CTkFrame):
    """Help and documentation page."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent, fg_color="transparent")
        self.viewmodel = HelpViewModel()
        self.viewmodel.add_observer(self._on_viewmodel_update)

        self._create_header()
        self._create_content()
        self._render_results()

    # ------------------------------------------------------------------ UI

    def _create_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(header, text="Help & Documentation",
                     font=get_font("default", weight="bold", size=24)).pack(side="left")

        self.search_entry = ctk.CTkEntry(
            header, placeholder_text="🔍 Search help topics...", width=300,
        )
        self.search_entry.pack(side="right", padx=5)
        self.search_entry.bind("<KeyRelease>", self._on_search_key)

    def _create_content(self) -> None:
        content_frame = ctk.CTkFrame(self)
        content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Left: topic list
        left = ctk.CTkFrame(content_frame, width=260)
        left.pack(side="left", fill="y", padx=(0, 10), pady=10)
        left.pack_propagate(False)

        ctk.CTkLabel(left, text="Topics", font=get_font("default", weight="bold", size=13)
                     ).pack(padx=10, pady=(10, 5), anchor="w")

        self.topic_list = ctk.CTkScrollableFrame(left)
        self.topic_list.pack(fill="both", expand=True, padx=5, pady=5)
        self._topic_buttons: dict[str, ctk.CTkButton] = {}

        # Right: topic body + shortcuts + diagnostics
        right = ctk.CTkFrame(content_frame)
        right.pack(side="left", fill="both", expand=True, pady=10)

        self.topic_body = ctk.CTkTextbox(right, font=get_font("default", size=11),
                                         state="disabled")
        self.topic_body.pack(fill="both", expand=True, padx=10, pady=(10, 5))

        bottom = ctk.CTkFrame(right, fg_color="transparent")
        bottom.pack(fill="x", padx=10, pady=(0, 10))

        SecondaryButton(bottom, text="⌨ Shortcuts", width=110,
                        command=self._show_shortcuts).pack(side="left", padx=5)
        SecondaryButton(bottom, text="🩺 Diagnostics", width=120,
                        command=self._run_diagnostics).pack(side="left", padx=5)
        SecondaryButton(bottom, text="🔄 Check Updates", width=130,
                        command=self._check_updates).pack(side="left", padx=5)

    # ------------------------------------------------------------------ render

    def _render_results(self) -> None:
        results = self.viewmodel.state.get("results", [])
        selected = self.viewmodel.state.get("selected_topic")

        for child in self.topic_list.winfo_children():
            child.destroy()
        self._topic_buttons = {}

        for topic in results:
            btn = ctk.CTkButton(
                self.topic_list,
                text=topic["title"],
                anchor="w",
                fg_color=("#3B8ED0", "#1F6AA5") if topic["id"] == selected else "transparent",
                hover_color=("#4a9ee0", "#2a7ab5"),
                text_color=("#ffffff", "#ffffff"),
                command=lambda t=topic["id"]: self._select_topic(t),
            )
            btn.pack(fill="x", pady=2)
            self._topic_buttons[topic["id"]] = btn

        topic = self.viewmodel.get_topic(selected) if selected else None
        self.topic_body.configure(state="normal")
        self.topic_body.delete("1.0", "end")
        if topic:
            self.topic_body.insert("end", f"{topic['title']}\n\n{topic['body']}\n")
        else:
            self.topic_body.insert("end", "No topics match your search.\n")
        self.topic_body.configure(state="disabled")

    def _select_topic(self, topic_id: str) -> None:
        self.viewmodel.select_topic(topic_id)
        self._render_results()

    def _on_search_key(self, _event: Any) -> None:
        self.viewmodel.search(self.search_entry.get())
        self._render_results()

    # ------------------------------------------------------------------ actions

    def _show_shortcuts(self) -> None:
        self.topic_body.configure(state="normal")
        self.topic_body.delete("1.0", "end")
        self.topic_body.insert("end", "Keyboard Shortcuts\n\n")
        for keys, desc in self.viewmodel.shortcuts:
            self.topic_body.insert("end", f"{keys:<16} {desc}\n")
        self.topic_body.configure(state="disabled")

    def _run_diagnostics(self) -> None:
        info = self.viewmodel.run_diagnostics()
        lines = [f"{k}: {v}" for k, v in info.items()]
        show_info("Diagnostics\n\n" + "\n".join(lines))

    def _check_updates(self) -> None:
        # Offline-safe: reports installed version; remote check lands with
        # update_service when a release channel is configured.
        from genestudio import __version__

        show_info(f"GeneStudio Pro v{__version__}\n\n"
                  "You are running the latest local build.\n"
                  "Remote update checks require a configured release channel.")

    # ------------------------------------------------------------------ VM

    def _on_viewmodel_update(self, key: str, value: Any) -> None:
        if key in {"help_results", "selected_topic"}:
            self._render_results()
