"""Footer status bar component."""

from datetime import datetime
from typing import Any

import customtkinter as ctk

from genestudio.platform.formatting import format_time
from genestudio.ui.theme_manager import get_font


class Footer(ctk.CTkFrame):
    """Status bar footer with system information."""
    
    def __init__(self, parent: Any) -> None:
        """Initialize footer."""
        super().__init__(parent, height=30, corner_radius=0)
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self,
            text="Ready",
            font=get_font("default", size=10),
            anchor="w"
        )
        self.status_label.grid(row=0, column=0, padx=10, sticky="w")
        
        # Center info
        self.info_label = ctk.CTkLabel(
            self,
            text="No project loaded",
            font=get_font("default", size=10),
            text_color="gray"
        )
        self.info_label.grid(row=0, column=1, sticky="ew")
        
        # Time label
        self.time_label = ctk.CTkLabel(
            self,
            text="",
            font=get_font("default", size=10),
            anchor="e"
        )
        self.time_label.grid(row=0, column=2, padx=10, sticky="e")
        
        # Start time update
        self._update_time()
        
    def _update_time(self) -> None:
        """Update time display."""
        current_time = format_time(datetime.now())
        self.time_label.configure(text=f"🕐 {current_time}")
        self.after(1000, self._update_time)
        
    def set_status(self, status: str) -> None:
        """Update status message."""
        self.status_label.configure(text=status)
        
    def set_info(self, info: str) -> None:
        """Update info message."""
        self.info_label.configure(text=info)


# -- module-level accessor (same pattern as set_toast_container) -----------

_footer_instance: "Footer | None" = None


def set_footer_instance(footer: "Footer") -> None:
    """Register the shell footer so pages can update status/info."""
    global _footer_instance
    _footer_instance = footer


def get_footer() -> "Footer | None":
    return _footer_instance


def set_footer_status(text: str) -> None:
    if _footer_instance is not None:
        _footer_instance.set_status(text)


def set_footer_info(text: str) -> None:
    if _footer_instance is not None:
        _footer_instance.set_info(text)
