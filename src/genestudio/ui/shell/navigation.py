"""Shell-level navigation registry.

Pages and components call ``navigate(page_id)`` without holding a
reference to ``MainWindow``; the shell registers its navigate handler
at startup (same pattern as ``set_toast_container``).
"""

from collections.abc import Callable

_navigator: Callable[[str], None] | None = None


def set_navigator(fn: Callable[[str], None]) -> None:
    """Register the shell navigation handler (called once by MainWindow)."""
    global _navigator
    _navigator = fn


def navigate(page_id: str) -> bool:
    """Navigate to a registered page. Returns False if no navigator set."""
    if _navigator is None:
        return False
    _navigator(page_id)
    return True
