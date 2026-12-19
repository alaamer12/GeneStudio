"""Single-instance guard for GeneStudio.

DuckDB is a single-writer embedded database: two app instances sharing
``genestudio.db`` corrupt each other's writes. This guard takes an advisory
OS-level lock on a sidecar file next to the database; the OS releases it
automatically when the holding process exits, so stale locks cannot occur.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, BinaryIO


class SingleInstanceLock:
    """Holds an OS file lock for the process lifetime."""

    def __init__(self, lock_path: Path) -> None:
        self._lock_path = lock_path
        self._handle: BinaryIO | None = None

    def acquire(self) -> bool:
        """Try to acquire the lock. Returns False if another instance holds it."""
        self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self._lock_path, "a+b")  # noqa: SIM115 - held open for process lifetime
        try:
            if sys.platform == "win32":
                import msvcrt

                handle.seek(0)
                # Lock one byte non-blocking; raises OSError if already locked
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False

        # Record owner for diagnostics
        handle.seek(0)
        handle.truncate()
        handle.write(f"pid={os.getpid()}\n".encode())
        handle.flush()
        self._handle = handle
        return True

    def release(self) -> None:
        """Release the lock and close the handle."""
        if self._handle is None:
            return
        try:
            if sys.platform == "win32":
                import msvcrt

                self._handle.seek(0)
                msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        finally:
            self._handle.close()
            self._handle = None

    def __enter__(self) -> SingleInstanceLock:
        if not self.acquire():
            raise RuntimeError("Another instance holds the lock")
        return self

    def __exit__(self, *exc: Any) -> None:
        self.release()


def acquire_single_instance(db_path: Path) -> SingleInstanceLock | None:
    """Acquire the single-instance lock next to ``db_path``.

    Returns the held lock object on success, ``None`` if another instance
    is already running.
    """
    lock = SingleInstanceLock(db_path.with_suffix(db_path.suffix + ".lock"))
    return lock if lock.acquire() else None
