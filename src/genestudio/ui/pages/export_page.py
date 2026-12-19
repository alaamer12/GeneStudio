"""Export page - data export configuration and history."""

from tkinter import filedialog
from typing import Any

import customtkinter as ctk

from genestudio.ui.components import PrimaryButton, SecondaryButton, show_error, show_success
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.export_viewmodel import ExportViewModel


class ExportPage(ctk.CTkFrame):
    """Data export page."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent, fg_color="transparent")
        self.viewmodel = ExportViewModel()
        self.viewmodel.add_observer(self._on_viewmodel_update)

        self._create_header()
        self._create_config()
        self._create_history()
        self._populate_sources()

    # ------------------------------------------------------------------ UI

    def _create_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(header, text="Export Data",
                     font=get_font("default", weight="bold", size=24)).pack(side="left")

        PrimaryButton(header, text="📤 Export", width=120,
                      command=self._run_export).pack(side="right")

    def _create_config(self) -> None:
        config_frame = ctk.CTkFrame(self)
        config_frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(config_frame, text="Export Configuration",
                     font=get_font("default", weight="bold", size=14)
                     ).pack(padx=20, pady=(20, 15), anchor="w")

        # Data source
        ctk.CTkLabel(config_frame, text="Data Source:",
                     font=get_font("default", size=11)).pack(padx=20, pady=(10, 5), anchor="w")

        self.kind_menu = ctk.CTkOptionMenu(
            config_frame,
            values=["sequences", "analyses", "project"],
            width=300,
            command=self._on_kind_changed,
        )
        self.kind_menu.set("sequences")
        self.kind_menu.pack(padx=20, pady=(0, 15), anchor="w")

        self.source_menu = ctk.CTkOptionMenu(
            config_frame, values=["All projects"], width=300,
            command=self._on_source_changed,
        )
        self.source_menu.pack(padx=20, pady=(0, 15), anchor="w")

        # Format
        ctk.CTkLabel(config_frame, text="Export Format:",
                     font=get_font("default", size=11)).pack(padx=20, pady=(10, 5), anchor="w")

        self.format_var = ctk.IntVar(value=0)
        self.format_buttons = {}
        format_frame = ctk.CTkFrame(config_frame, fg_color="transparent")
        format_frame.pack(padx=20, pady=(0, 15), anchor="w")
        for i, fmt in enumerate(["fasta", "csv", "json", "xlsx", "genbank"]):
            rb = ctk.CTkRadioButton(
                format_frame, text=fmt.upper(), value=i, variable=self.format_var,
                command=lambda f=fmt: self.viewmodel.set_format(f),
            )
            rb.pack(side="left", padx=10)
            self.format_buttons[fmt] = rb

        # Options
        ctk.CTkLabel(config_frame, text="Options:",
                     font=get_font("default", size=11)).pack(padx=20, pady=(15, 5), anchor="w")

        self.meta_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(config_frame, text="Include metadata",
                        variable=self.meta_var,
                        command=lambda: self.viewmodel.toggle_option("include_metadata")
                        ).pack(padx=20, pady=5, anchor="w")
        self.results_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(config_frame, text="Include analysis results",
                        variable=self.results_var,
                        command=lambda: self.viewmodel.toggle_option("include_results")
                        ).pack(padx=20, pady=5, anchor="w")
        self.compress_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(config_frame, text="Compress output",
                        variable=self.compress_var,
                        command=lambda: self.viewmodel.toggle_option("compress")
                        ).pack(padx=20, pady=5, anchor="w")

        # Output location
        ctk.CTkLabel(config_frame, text="Output Location:",
                     font=get_font("default", size=11)).pack(padx=20, pady=(15, 5), anchor="w")

        location_frame = ctk.CTkFrame(config_frame, fg_color="transparent")
        location_frame.pack(fill="x", padx=20, pady=(0, 20))

        self.dir_entry = ctk.CTkEntry(
            location_frame, placeholder_text="Default: app exports folder",
            width=400,
        )
        self.dir_entry.pack(side="left", padx=(0, 10))
        self.dir_entry.bind("<FocusOut>",
                            lambda e: self.viewmodel.set_output_dir(self.dir_entry.get()))

        SecondaryButton(location_frame, text="Browse", width=100,
                        command=self._browse_dir).pack(side="left")

    def _create_history(self) -> None:
        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(frame, text="Recent Exports",
                     font=get_font("default", weight="bold", size=14)
                     ).pack(padx=20, pady=(15, 10), anchor="w")

        self.history_box = ctk.CTkTextbox(frame, font=get_font("monospace", size=10),
                                          height=160, state="disabled")
        self.history_box.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        btns = ctk.CTkFrame(frame, fg_color="transparent")
        btns.pack(fill="x", padx=20, pady=(0, 15))
        SecondaryButton(btns, text="📂 Open Location", width=140,
                        command=self._open_last_export).pack(side="left", padx=5)
        SecondaryButton(btns, text="🔄 Refresh", width=110,
                        command=self.viewmodel.refresh_exports).pack(side="left", padx=5)

    # ------------------------------------------------------------------ actions

    def _on_kind_changed(self, kind: str) -> None:
        self.viewmodel.set_kind(kind)
        # FASTA only valid for sequences; sync radio availability
        for fmt, rb in self.format_buttons.items():
            if fmt in ("fasta", "genbank") and kind != "sequences":
                rb.configure(state="disabled")
            else:
                rb.configure(state="normal")
        if kind != "sequences" and self.viewmodel.state.get("format") in ("fasta", "genbank"):
            self.format_var.set(1)

    def _on_source_changed(self, _value: str) -> None:
        # Map "All projects" -> None, otherwise look up id by name
        projects = {p["name"]: p["id"] for p in self.viewmodel.state.get("projects", [])}
        name = self.source_menu.get()
        self.viewmodel.set_source(projects.get(name))

    def _populate_sources(self) -> None:
        names = ["All projects"] + [
            p["name"] for p in self.viewmodel.state.get("projects", [])
        ]
        self.source_menu.configure(values=names)

    def _browse_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, path)
            self.viewmodel.set_output_dir(path)

    def _run_export(self) -> None:
        result = self.viewmodel.run_export()
        if result:
            show_success(f"Exported {result['rows']} rows -> {result['path']}")
        else:
            show_error("Export failed - check error state")

    def _open_last_export(self) -> None:
        exports = self.viewmodel.state.get("exports", [])
        if exports:
            self.viewmodel.open_export_location(exports[0]["id"])

    # ------------------------------------------------------------------ VM

    def _on_viewmodel_update(self, key: str, value: Any) -> None:
        if key == "exports":
            self._render_history()
        elif key == "error" and value:
            show_error(str(value))

    def _render_history(self) -> None:
        exports = self.viewmodel.state.get("exports", [])
        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", "end")
        for e in exports[:50]:
            self.history_box.insert(
                "end",
                f"{e.get('created_at', '')}  {e.get('kind', '')}  ->  {e.get('file_path', '')}\n",
            )
        self.history_box.configure(state="disabled")
