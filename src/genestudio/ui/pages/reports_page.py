"""Reports page - template-driven report generation and history."""

import contextlib
from typing import Any

import customtkinter as ctk

from genestudio.ui.components import (
    ActionCard,
    DataTable,
    PrimaryButton,
    SecondaryButton,
    show_error,
    show_success,
)
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.report_viewmodel import ReportViewModel


class ReportsPage(ctk.CTkFrame):
    """Reports generation and management page."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent, fg_color="transparent")
        self.viewmodel = ReportViewModel()
        self.viewmodel.add_observer(self._on_viewmodel_update)
        self._report_rows: dict[int, dict[str, Any]] = {}

        self._create_header()
        self._create_templates()
        self._create_reports_table()
        self._refresh_table()

    # ------------------------------------------------------------------ UI

    def _create_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(header, text="Reports",
                     font=get_font("default", weight="bold", size=24)).pack(side="left")

        fmt_frame = ctk.CTkFrame(header, fg_color="transparent")
        fmt_frame.pack(side="right", padx=5)
        ctk.CTkLabel(fmt_frame, text="Format:", font=get_font("default", size=11)).pack(side="left")
        self.format_menu = ctk.CTkOptionMenu(
            fmt_frame, values=["html", "md", "pdf"], width=90,
            command=lambda v: self.viewmodel.update_state("selected_format", v),
        )
        self.format_menu.set("html")
        self.format_menu.pack(side="left", padx=5)

        SecondaryButton(header, text="🗑 Delete", width=100,
                        command=self._delete_selected).pack(side="right", padx=5)
        SecondaryButton(header, text="📂 Open", width=100,
                        command=self._open_selected).pack(side="right", padx=5)
        PrimaryButton(header, text="🔄 Refresh", width=110,
                      command=self.viewmodel.refresh_reports).pack(side="right", padx=5)

    def _create_templates(self) -> None:
        templates_frame = ctk.CTkFrame(self)
        templates_frame.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkLabel(templates_frame, text="Report Templates",
                     font=get_font("default", weight="bold", size=14)
                     ).pack(padx=20, pady=(15, 10), anchor="w")

        grid = ctk.CTkFrame(templates_frame, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=(0, 15))

        templates = self.viewmodel.get_state("templates", {})
        buttons = {
            "analysis_summary": "Generate",
            "quality": "Generate",
            "custom": "Generate",
        }
        for _i, (key, label) in enumerate(templates.items()):
            card = ActionCard(
                grid, title=label,
                description=self._template_desc(key),
                button_text=buttons.get(key, "Generate"),
                command=lambda k=key: self._generate(k),
            )
            card.pack(side="left", padx=5, fill="both", expand=True)

    @staticmethod
    def _template_desc(key: str) -> str:
        return {
            "analysis_summary": "Comprehensive analysis results",
            "quality": "Sequence quality metrics",
            "custom": "Build your own report",
        }.get(key, "")

    def _create_reports_table(self) -> None:
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(frame, text="Recent Reports",
                     font=get_font("default", weight="bold", size=14)
                     ).pack(padx=20, pady=(15, 10), anchor="w")

        self.table = DataTable(
            frame,
            columns=["Report Name", "Type", "Generated", "Format", "Status"],
        )
        self.table.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    # ------------------------------------------------------------------ data

    def _refresh_table(self) -> None:
        with contextlib.suppress(Exception):
            self.table.clear()
        self._report_rows = {}
        for row in self.viewmodel.get_state("reports", []):
            rid = row.get("id")
            self._report_rows[rid] = row
            self.table.add_row([
                row.get("name", ""), row.get("type", ""),
                row.get("generated", ""), row.get("format", ""),
                row.get("status", ""),
            ])

    def _selected_report_id(self) -> Any:
        """Resolve the selected tree row to its report id."""
        selection = self.table.tree.selection()
        reports = self.viewmodel.get_state("reports", [])
        if selection:
            children = list(self.table.tree.get_children())
            try:
                idx = children.index(selection[0])
                return reports[idx]["id"]
            except (ValueError, IndexError):
                return None
        return reports[0]["id"] if reports else None

    def _generate(self, template_key: str) -> None:
        result = self.viewmodel.generate(template_key)
        if result:
            show_success(f"Report generated: {result['title']}")
        else:
            show_error("Report generation failed")

    def _open_selected(self) -> None:
        rid = self._selected_report_id()
        if rid is None:
            show_error("No reports available")
            return
        if not self.viewmodel.open_report(rid):
            show_error("Could not open report file")

    def _delete_selected(self) -> None:
        rid = self._selected_report_id()
        if rid is None:
            show_error("No reports available")
            return
        if self.viewmodel.delete_report(rid):
            show_success("Report deleted")
        else:
            show_error("Delete failed")

    # ------------------------------------------------------------------ VM

    def _on_viewmodel_update(self, key: str, value: Any) -> None:
        if key == "reports":
            self._refresh_table()
        elif key == "error":
            show_error(str(value))
