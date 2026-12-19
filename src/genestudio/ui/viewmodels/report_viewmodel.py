"""ViewModel for the Reports page."""

from __future__ import annotations

from typing import Any

from genestudio.services.report_service import REPORT_FORMATS, ReportService
from genestudio.services.session import get_session
from genestudio.types.brands import ProjectId, make_project_id
from genestudio.ui.viewmodels.base_viewmodel import BaseViewModel


class ReportViewModel(BaseViewModel):
    """Binds ReportsPage to ReportService."""

    def __init__(self) -> None:
        # BaseViewModel.__init__ dispatches _initialize_state(), which needs
        # the service - create it before super().__init__().
        self._service = ReportService(get_session().account_id)
        super().__init__()

    def _initialize_state(self) -> None:
        self.state.update({
            "templates": self._service.list_templates(),
            "reports": [],
            "selected_format": "html",
            "last_generated": None,
        })
        self.refresh_reports()

    # -- queries ------------------------------------------------------------

    def refresh_reports(self) -> None:
        try:
            rows = self._service.list_reports()
            self.update_state("reports", [
                {
                    "id": r["id"],
                    "name": r["title"],
                    "type": r.get("format", "").upper(),
                    "generated": str(r.get("created_at", "")),
                    "format": (r.get("format") or "").upper(),
                    "status": "Ready",
                    "file_path": r.get("file_path"),
                }
                for r in rows
            ])
        except Exception as e:
            self.set_error(str(e), "reports")

    # -- commands -----------------------------------------------------------

    def generate(self, template: str, fmt: str | None = None,
                 project_id: int | None = None) -> dict[str, Any] | None:
        fmt = fmt or self.state.get("selected_format", "html")
        if fmt not in REPORT_FORMATS:
            self.set_error(f"unsupported format {fmt!r}", "generate")
            return None
        pid: ProjectId | None = make_project_id(project_id) if project_id is not None else None
        try:
            row = self._service.generate_report(template, fmt, pid)
            self.update_state("last_generated", row)
            self.refresh_reports()
            self.notify_observers("report_generated", row)
            return row
        except Exception as e:
            self.set_error(str(e), "generate")
            self.notify_observers("error", str(e))
            return None

    def open_report(self, report_id: int) -> bool:
        try:
            return self._service.open_report(report_id)
        except Exception as e:
            self.set_error(str(e), "open")
            return False

    def delete_report(self, report_id: int) -> bool:
        try:
            ok = self._service.delete_report(report_id)
            if ok:
                self.refresh_reports()
            return ok
        except Exception as e:
            self.set_error(str(e), "delete")
            return False

    def get_state_value(self, key: str, default: Any = None) -> Any:
        return self.get_state(key, default)
