"""TextHistory - bounded undo/redo snapshot stack for text editors.

Domain-free: stores opaque snapshots supplied by the caller (the editor
owns serialization). Bounded, deduplicates consecutive identical states,
and supports undo/redo traversal. Used by the workspace editor for
content-level undo that survives programmatic inserts (paste, import,
file open) which bypass Tk's built-in edit undo.
"""

from __future__ import annotations

from typing import Generic, TypeVar

T = TypeVar("T")


class TextHistory(Generic[T]):
    """Undo/redo stack over caller-supplied snapshots."""

    def __init__(self, max_states: int = 50) -> None:
        self._max = max_states
        self._undo: list[T] = []
        self._redo: list[T] = []
        self._current: T | None = None
        self._has_current = False

    # -- mutation ---------------------------------------------------------

    def record(self, state: T) -> None:
        """Record a new state; invalidates the redo branch."""
        if self._has_current and state == self._current:
            return
        if self._has_current and self._current is not None:
            self._undo.append(self._current)
            if len(self._undo) > self._max:
                self._undo.pop(0)
        self._current = state
        self._has_current = True
        self._redo.clear()

    def undo(self) -> T | None:
        """Move one step back; returns the state to restore, or None."""
        if not self._undo:
            return None
        if self._current is not None:
            self._redo.append(self._current)
        self._current = self._undo.pop()
        return self._current

    def redo(self) -> T | None:
        """Move one step forward; returns the state to restore, or None."""
        if not self._redo:
            return None
        if self._current is not None:
            self._undo.append(self._current)
        self._current = self._redo.pop()
        return self._current

    # -- introspection ------------------------------------------------------

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def current(self) -> T | None:
        return self._current if self._has_current else None

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._current = None
        self._has_current = False
