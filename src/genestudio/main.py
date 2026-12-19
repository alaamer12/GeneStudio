"""
GeneStudio Pro - Enterprise Edition

A professional desktop GUI application for DNA sequence analysis implementing
core bioinformatics algorithms with enterprise-grade multi-page interface.
"""

__version__ = "1.1.0"

import sys

import customtkinter as ctk

from genestudio.platform.platform_dirs import get_database_dir
from genestudio.platform.single_instance import acquire_single_instance
from genestudio.ui.shell.main_window import MainWindowPro


def main() -> None:
    """Main entry point for GeneStudio Pro application."""
    # Single-instance guard: DuckDB is single-writer; a second instance must
    # not open the same database file.
    db_dir = get_database_dir()
    instance_lock = acquire_single_instance(db_dir / "genestudio.db")
    if instance_lock is None:
        root = ctk.CTk()
        root.withdraw()
        from tkinter import messagebox

        messagebox.showerror(
            "GeneStudio Pro",
            "GeneStudio is already running.\n\n"
            "Only one instance can use the database at a time.",
        )
        root.destroy()
        sys.exit(1)

    # Set appearance mode and color theme
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # Create and run enterprise application
    app = MainWindowPro()
    try:
        app.mainloop()
    finally:
        # Shutdown lifecycle: close pooled DB connections before exit
        try:
            from genestudio.persistence.db_manager import DatabaseManager

            DatabaseManager.shutdown_if_initialized()
        except Exception:
            pass
        instance_lock.release()


if __name__ == "__main__":
    main()
