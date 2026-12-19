"""Page Manager - Central routing and page management system."""

from collections.abc import Callable
from typing import Any

import customtkinter as ctk

from genestudio.platform.logger import get_logger
from genestudio.ui.components.error_boundary import ErrorFallback


class PageManager:
    """Manages page registration, routing, and navigation.

    Every page is constructed inside an error boundary: a page that raises
    during build renders ``ErrorFallback`` instead of crashing the shell.
    """

    def __init__(self, parent: ctk.CTkFrame) -> None:
        """
        Initialize page manager.

        Args:
            parent: Parent frame to contain pages
        """
        self.parent = parent
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.page_constructors: dict[str, Callable[..., Any]] = {}
        self.current_page: str | None = None
        self.history: list[str] = []
        self._logger = get_logger("PageManager")

    def register_page(self, name: str, page_constructor: Callable[..., Any]) -> None:
        """
        Register a page constructor.

        Args:
            name: Page identifier
            page_constructor: Function that creates the page
        """
        self.page_constructors[name] = page_constructor

    def _build_page(self, name: str) -> ctk.CTkFrame:
        """Construct a page; on failure return an ErrorFallback widget."""
        ctor = self.page_constructors[name]
        try:
            return ctor(self.parent)
        except Exception as e:
            self._logger.error("Page '%s' failed to build: %s", name, e, exc_info=True)
            try:
                return ErrorFallback(
                    self.parent, error=e, context=f"page:{name}"
                )
            except Exception:
                # Last resort: bare frame so navigation still works
                frame = ctk.CTkFrame(self.parent, fg_color="transparent")
                ctk.CTkLabel(
                    frame, text=f"Page '{name}' failed to load.",
                    text_color="#ff6666",
                ).pack(pady=40)
                return frame

    def show_page(self, name: str) -> None:
        """
        Show a specific page.

        Args:
            name: Page identifier
        """
        # Hide current page
        if self.current_page and self.current_page in self.pages:
            self.pages[self.current_page].pack_forget()

        # Create page if it doesn't exist (fallback for non-preloaded pages)
        if name not in self.pages:
            if name in self.page_constructors:
                self.pages[name] = self._build_page(name)
            else:
                raise ValueError(f"Page '{name}' not registered")

        # Show new page
        self.pages[name].pack(fill="both", expand=True)

        # Update history
        if self.current_page and self.current_page != name:
            self.history.append(self.current_page)
        self.current_page = name

    def go_back(self) -> None:
        """Navigate to previous page in history."""
        if self.history:
            previous_page = self.history.pop()
            self.show_page(previous_page)

    def get_current_page(self) -> str | None:
        """Get current page name."""
        return self.current_page
