"""ViewModel for the Help page: topic search, shortcuts, diagnostics."""

from __future__ import annotations

import platform
import sys
from typing import Any, ClassVar

from genestudio import __version__
from genestudio.services.session import get_session
from genestudio.ui.viewmodels.base_viewmodel import BaseViewModel


class HelpViewModel(BaseViewModel):
    """Searchable help index + system diagnostics for HelpPage."""

    TOPICS: ClassVar[list[dict[str, str]]] = [
        {"id": "getting_started", "title": "Getting Started",
         "keywords": "start begin welcome intro new user",
         "body": "Create a project, import sequences, run analyses, and export results."},
        {"id": "projects", "title": "Projects",
         "keywords": "project create manage organize template",
         "body": "Projects group sequences and analyses. Use the Projects page to create, archive, or delete them."},
        {"id": "workspace", "title": "Workspace",
         "keywords": "workspace editor sequence text file open find undo",
         "body": "The workspace edits sequence text with undo/redo history, file open, and in-editor find."},
        {"id": "analysis", "title": "Analysis Tools",
         "keywords": "gc content reverse complement translate pattern approximate hamming",
         "body": "Run GC content, reverse complement, translation, pattern matching, and approximate matching on sequences."},
        {"id": "pattern_matching", "title": "Pattern Matching",
         "keywords": "pattern boyer moore suffix kmp search motif",
         "body": "Search for motifs using Boyer-Moore, KMP, or suffix-array algorithms with project filtering."},
        {"id": "visualization", "title": "Visualization",
         "keywords": "chart plot graph 3d heatmap export png",
         "body": "Interactive 2D/3D charts with hover crosshair, zoom, pan, legend toggle, and PNG/SVG/PDF export."},
        {"id": "graph_analysis", "title": "Graph Analysis",
         "keywords": "graph overlap debruijn network nodes edges",
         "body": "Build overlap and De Bruijn graphs from sequences and inspect them in 3D."},
        {"id": "reports", "title": "Reports",
         "keywords": "report pdf html markdown generate summary quality",
         "body": "Generate Analysis Summary, Quality, or Custom reports in HTML, Markdown, or PDF."},
        {"id": "export", "title": "Export Data",
         "keywords": "export fasta csv json xlsx download file",
         "body": "Export sequences, analyses, or whole projects to FASTA, CSV, JSON, or Excel files."},
        {"id": "settings", "title": "Settings",
         "keywords": "settings theme dark light font reduced motion",
         "body": "Appearance, theme, fonts, and accessibility options including reduced motion."},
        {"id": "accounts", "title": "Accounts & Security",
         "keywords": "account sign in password recovery lock notifications",
         "body": "Local accounts with Argon2id passwords, lockout protection, recovery codes, and per-account data isolation."},
        {"id": "shortcuts", "title": "Keyboard Shortcuts",
         "keywords": "shortcut keyboard ctrl hotkey",
         "body": "Ctrl+F find, Ctrl+S save, Ctrl+Z undo, Ctrl+Y redo, Escape close dialogs."},
    ]

    SHORTCUTS: ClassVar[list[tuple[str, str]]] = [
        ("Ctrl+F", "Find in editor / search"),
        ("Ctrl+S", "Save current work"),
        ("Ctrl+Z", "Undo"),
        ("Ctrl+Y", "Redo"),
        ("Ctrl+N", "New project"),
        ("Ctrl+O", "Open file / project"),
        ("Escape", "Close dialog / cancel"),
        ("Middle-drag", "Pan charts"),
        ("Scroll", "Zoom charts"),
        ("R / G / C", "Reset view / toggle grid / crosshair (plots)"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._initialize_state()

    def _initialize_state(self) -> None:
        self.state.update({
            "query": "",
            "results": list(self.TOPICS),
            "selected_topic": self.TOPICS[0]["id"],
            "diagnostics": None,
        })

    # -- search ---------------------------------------------------------------

    def search(self, query: str) -> None:
        self.update_state("query", query)
        q = query.strip().lower()
        if not q:
            results = list(self.TOPICS)
        else:
            terms = q.split()
            results = [
                t for t in self.TOPICS
                if all(term in (t["title"] + " " + t["keywords"] + " " + t["body"]).lower()
                       for term in terms)
            ]
        self.update_state("results", results)
        if results and self.state.get("selected_topic") not in {t["id"] for t in results}:
            self.update_state("selected_topic", results[0]["id"])
        self.notify_observers("help_results", results)

    def select_topic(self, topic_id: str) -> None:
        self.update_state("selected_topic", topic_id)

    def get_topic(self, topic_id: str) -> dict[str, Any] | None:
        return next((t for t in self.TOPICS if t["id"] == topic_id), None)

    # -- diagnostics ----------------------------------------------------------

    def run_diagnostics(self) -> dict[str, Any]:
        """Collect local system diagnostics (offline-safe)."""
        info: dict[str, Any] = {
            "version": __version__,
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "account_id": get_session().account_id,
        }
        try:
            import duckdb
            info["duckdb"] = duckdb.__version__
        except Exception:
            info["duckdb"] = "unavailable"
        try:
            import customtkinter
            info["customtkinter"] = customtkinter.__version__
        except Exception:
            info["customtkinter"] = "unavailable"
        try:
            import matplotlib
            info["matplotlib"] = matplotlib.__version__
        except Exception:
            info["matplotlib"] = "unavailable"
        self.update_state("diagnostics", info)
        self.notify_observers("diagnostics", info)
        return info

    @property
    def shortcuts(self) -> list[tuple[str, str]]:
        return list(self.SHORTCUTS)
