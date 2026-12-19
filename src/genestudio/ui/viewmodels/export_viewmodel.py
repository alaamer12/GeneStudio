"""ViewModel for the Export page."""

from __future__ import annotations

from typing import Any

from genestudio.services.export_service import EXPORT_FORMATS, EXPORT_KINDS, ExportService
from genestudio.services.project_service import ProjectService
from genestudio.services.session import get_session
from genestudio.ui.viewmodels.base_viewmodel import BaseViewModel


class ExportViewModel(BaseViewModel):
    """Binds ExportPage to ExportService."""

    def __init__(self) -> None:
        # BaseViewModel.__init__ dispatches _initialize_state(), which needs
        # the services - create them before super().__init__().
        aid = get_session().account_id
        self._service = ExportService(aid)
        self._project_service = ProjectService(account_id=aid)
        super().__init__()

    def _initialize_state(self) -> None:
        projects = []
        try:
            ok, plist = self._project_service.list_projects()
            if ok and isinstance(plist, list):
                projects = [{"id": p.id, "name": p.name} for p in plist]
        except Exception:
            pass
        self.state.update({
            "kinds": list(EXPORT_KINDS),
            "formats": list(EXPORT_FORMATS),
            "projects": projects,
            "kind": "sequences",
            "format": "fasta",
            "source_id": None,
            "include_metadata": True,
            "include_results": True,
            "compress": False,
            "output_dir": "",
            "exports": [],
            "last_export": None,
        })
        self.refresh_exports()

    def refresh_exports(self) -> None:
        try:
            self.update_state("exports", self._service.list_exports())
        except Exception as e:
            self.set_error(str(e), "exports")

    def set_kind(self, kind: str) -> None:
        self.update_state("kind", kind)
        # Sequence-only formats (FASTA/GenBank) don't apply to other kinds
        if kind != "sequences" and self.state.get("format") in ("fasta", "genbank"):
            self.update_state("format", "csv")

    def set_format(self, fmt: str) -> None:
        self.update_state("format", fmt)

    def set_source(self, project_id: int | None) -> None:
        self.update_state("source_id", project_id)

    def set_output_dir(self, path: str) -> None:
        self.update_state("output_dir", path)

    def toggle_option(self, key: str) -> None:
        self.update_state(key, not bool(self.state.get(key)))

    def run_export(self) -> dict[str, Any] | None:
        try:
            out_dir = self.state.get("output_dir") or None
            result = self._service.export(
                kind=self.state["kind"],
                fmt=self.state["format"],
                source_id=self.state.get("source_id"),
                include_metadata=bool(self.state.get("include_metadata")),
                output_dir=out_dir,
            )
            self.update_state("last_export", result)
            self.refresh_exports()
            self.notify_observers("export_done", result)
            return result
        except Exception as e:
            self.set_error(str(e), "export")
            self.notify_observers("error", str(e))
            return None

    def open_export_location(self, export_id: int) -> bool:
        try:
            return self._service.open_export(export_id)
        except Exception as e:
            self.set_error(str(e), "open_export")
            return False
