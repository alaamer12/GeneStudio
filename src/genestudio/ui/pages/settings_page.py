"""Settings page - fully bound to SettingsViewModel."""

from typing import Any

import customtkinter as ctk

from genestudio.ui.components import PrimaryButton, SecondaryButton, show_error, show_success
from genestudio.ui.components.themed_tooltips import (
    TooltipTemplates,
    create_info_button_with_tooltip,
    create_tooltip,
    create_validation_tooltip,
)
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.settings_viewmodel import SettingsViewModel


class SettingsPage(ctk.CTkFrame):
    """Application settings page."""

    def __init__(self, parent: Any) -> None:
        super().__init__(parent, fg_color="transparent")

        self.viewmodel = SettingsViewModel()
        self.viewmodel.load()

        self._build_header()
        self._build_tabs()
        self._bind_status()

    # -- chrome -----------------------------------------------------------------

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)

        title_container = ctk.CTkFrame(header, fg_color="transparent")
        title_container.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_container, text="Settings", font=get_font("default", weight="bold", size=24)
        ).pack(side="left")

        _, _ = create_info_button_with_tooltip(
            title_container,
            "Application Settings\n\n"
            "Customize GeneStudio Pro to your preferences:\n\n"
            "• Appearance: Theme, colors, and visual settings\n"
            "• Preferences: Workflow and behavior options\n"
            "• Advanced: Performance and debugging settings\n\n"
            "Changes are staged until you press Save Settings."
        )

        self.save_button = PrimaryButton(
            header, text="💾 Save Settings", width=140, command=self._on_save
        )
        self.save_button.pack(side="right", padx=5)

        self.reset_button = SecondaryButton(
            header, text="↩️ Reset", width=100, command=self._on_reset
        )
        self.reset_button.pack(side="right", padx=5)

        self.status_label = ctk.CTkLabel(
            header, text="", font=get_font("default", size=10), text_color="gray"
        )
        self.status_label.pack(side="right", padx=10)

        create_tooltip(
            self.save_button,
            TooltipTemplates.keyboard_shortcut(
                "Save all settings changes and apply them immediately", "Ctrl+S"
            )
        )
        create_tooltip(
            self.reset_button,
            "Reset all settings to their packaged defaults. "
            "This action cannot be undone."
        )
        self.bind("<Control-s>", lambda e: self._on_save())

    def _bind_status(self) -> None:
        def on_state(key: Any, value: Any) -> None:
            if key == "message" and value:
                kind = self.viewmodel.get_state("message_kind", "info")
                self.status_label.configure(text=value)
                if kind == "error":
                    show_error(value)
                elif kind == "success":
                    show_success(value)
        self.viewmodel.add_observer(on_state)

    # -- tabs ---------------------------------------------------------------------

    def _build_tabs(self) -> None:
        tabview = ctk.CTkTabview(self)
        tabview.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self._build_appearance_tab(tabview.add("Appearance"))
        self._build_preferences_tab(tabview.add("Preferences"))
        self._build_advanced_tab(tabview.add("Advanced"))

    # -- helpers --------------------------------------------------------------------

    def _bool_var(self, key: str, parent: Any, **kwargs: Any) -> Any:
        var = ctk.BooleanVar(value=bool(self.viewmodel.value(key, False)))
        widget = ctk.CTkCheckBox(
            parent, text=kwargs.pop("text"), variable=var,
            command=lambda k=key, v=var: self.viewmodel.set_value(k, v.get()),
            **kwargs,
        )
        return widget, var

    def _entry_var(self, key: str, parent: Any, width: Any = 100, **kwargs: Any) -> Any:
        entry = ctk.CTkEntry(
            parent, width=width,
            placeholder_text=str(kwargs.pop("placeholder", "")),
        )
        entry.insert(0, str(self.viewmodel.value(key, "")))

        def commit(_event: Any = None) -> None:
            raw = entry.get().strip()
            try:
                self.viewmodel.set_value(key, int(raw))
            except ValueError:
                self.viewmodel.set_value(key, raw)
        entry.bind("<FocusOut>", commit)
        entry.bind("<Return>", commit)
        return entry

    # -- appearance tab ---------------------------------------------------------------

    def _build_appearance_tab(self, tab: Any) -> None:
        ctk.CTkLabel(tab, text="Theme", font=get_font("default", weight="bold", size=12)
                     ).pack(padx=20, pady=(20, 10), anchor="w")

        theme_values = ["Dark", "Light", "System"]
        current_theme = str(self.viewmodel.value("theme", "dark")).capitalize()
        self.theme_menu = ctk.CTkOptionMenu(
            tab, values=theme_values, width=200,
            command=lambda v: self.viewmodel.set_value("theme", v.lower()),
        )
        self.theme_menu.set(current_theme if current_theme in theme_values else "Dark")
        self.theme_menu.pack(padx=20, pady=(0, 20), anchor="w")

        ctk.CTkLabel(tab, text="Color Scheme", font=get_font("default", weight="bold", size=12)
                     ).pack(padx=20, pady=(10, 10), anchor="w")

        color_values = ["Blue", "Green", "Purple", "Red"]
        current_scheme = str(self.viewmodel.value("color_scheme", "blue")).capitalize()
        self.color_menu = ctk.CTkOptionMenu(
            tab, values=color_values, width=200,
            command=lambda v: self.viewmodel.set_value("color_scheme", v.lower()),
        )
        self.color_menu.set(current_scheme if current_scheme in color_values else "Blue")
        self.color_menu.pack(padx=20, pady=(0, 20), anchor="w")

        font_frame = ctk.CTkFrame(tab, fg_color="transparent")
        font_frame.pack(padx=20, pady=(10, 10), anchor="w", fill="x")
        ctk.CTkLabel(font_frame, text="Font Size", font=get_font("default", weight="bold", size=12)
                     ).pack(anchor="w")

        self.font_value_label = ctk.CTkLabel(font_frame, text="", font=get_font("default", size=10))
        self.font_value_label.pack(anchor="w")

        font_size = int(self.viewmodel.value("font_size", 12) or 12)
        self.font_slider = ctk.CTkSlider(
            font_frame, from_=10, to=20, number_of_steps=10, width=300,
            command=self._on_font_slider,
        )
        self.font_slider.set(font_size)
        self._on_font_slider(font_size)
        self.font_slider.pack(pady=(4, 0), fill="x")

        create_tooltip(self.theme_menu,
            "Application Theme\n\nDark / Light / System appearance mode.")
        create_tooltip(self.color_menu,
            "Color Scheme\n\nAccent color for buttons and highlights.")
        create_tooltip(self.font_slider,
            "Font Size\n\nBase font size (10-20pt) applied across the UI.")

    def _on_font_slider(self, value: Any) -> None:
        size = round(value)
        self.font_value_label.configure(text=f"{size} pt")
        self.viewmodel.set_value("font_size", size)

    # -- preferences tab --------------------------------------------------------------

    def _build_preferences_tab(self, tab: Any) -> None:
        checks = [
            ("auto_save", "Auto-save projects",
             "Automatically save project changes at regular intervals."),
            ("show_line_numbers", "Show line numbers in editor",
             "Display line numbers in the sequence editor."),
            ("word_wrap", "Word wrap",
             "Wrap long sequence lines in the editor."),
            ("syntax_highlighting", "Enable syntax highlighting",
             "Color-code nucleotides and sequence elements."),
            ("confirm_deletions", "Confirm before deleting",
             "Show confirmation dialogs before permanent deletions."),
            ("show_tooltips", "Show tooltips",
             "Display helpful tooltips on hover."),
            ("reduced_motion", "Reduce motion",
             "Disable chart animations and transitions (accessibility)."),
        ]
        for key, label, tip in checks:
            widget, _ = self._bool_var(key, tab, text=label)
            widget.pack(padx=20, pady=10, anchor="w")
            create_tooltip(widget, tip)

    # -- advanced tab ------------------------------------------------------------------

    def _build_advanced_tab(self, tab: Any) -> None:
        perf_header = ctk.CTkFrame(tab, fg_color="transparent")
        perf_header.pack(padx=20, pady=(20, 10), anchor="w", fill="x")
        ctk.CTkLabel(perf_header, text="Performance", font=get_font("default", weight="bold", size=12)
                     ).pack(side="left", anchor="w")
        _, _ = create_info_button_with_tooltip(
            perf_header,
            "Performance Settings\n\nMax threads and cache size control "
            "computational throughput vs. resource usage.",
        )

        threads_label = ctk.CTkLabel(tab, text="Max threads:", font=get_font("default", size=10))
        threads_label.pack(padx=20, pady=(5, 2), anchor="w")
        self.threads_entry = self._entry_var("max_threads", tab, width=100, placeholder="4")
        self.threads_entry.pack(padx=20, pady=(0, 15), anchor="w")

        cache_label = ctk.CTkLabel(tab, text="Cache size (MB):", font=get_font("default", size=10))
        cache_label.pack(padx=20, pady=(5, 2), anchor="w")
        self.cache_entry = self._entry_var("cache_size_mb", tab, width=100, placeholder="512")
        self.cache_entry.pack(padx=20, pady=(0, 15), anchor="w")

        idle_label = ctk.CTkLabel(
            tab, text="Idle lock timeout (minutes):", font=get_font("default", size=10)
        )
        idle_label.pack(padx=20, pady=(5, 2), anchor="w")
        self.idle_entry = self._entry_var(
            "session_idle_timeout_minutes", tab, width=100, placeholder="15"
        )
        self.idle_entry.pack(padx=20, pady=(0, 15), anchor="w")

        for key, label, tip in [
            ("debug_mode", "Enable debug mode",
             "Activate detailed debugging information and developer tools."),
            ("enable_logging", "Log all operations",
             "Record detailed logs of all application activities."),
        ]:
            widget, _ = self._bool_var(key, tab, text=label)
            widget.pack(padx=20, pady=10, anchor="w")
            create_tooltip(widget, tip)

        create_validation_tooltip(
            self.threads_entry,
            TooltipTemplates.validation_format(
                "Maximum Threads", "Number of CPU cores (1-16)", "4"
            )
        )
        create_validation_tooltip(
            self.cache_entry,
            TooltipTemplates.validation_format(
                "Cache Size", "Memory for caching results in MB (64-2048)", "512"
            )
        )

    # -- actions -------------------------------------------------------------------------

    def _on_save(self) -> None:
        _ok, msg = self.viewmodel.save()
        # values already refreshed inside save(); reflect dirty state on controls
        self.status_label.configure(text=msg)

    def _on_reset(self) -> None:
        from genestudio.ui.components import ConfirmDialog
        ConfirmDialog(
            self,
            title="Reset Settings",
            message="Reset ALL settings to packaged defaults? This cannot be undone.",
            on_confirm=self._do_reset,
        )

    def _do_reset(self) -> None:
        for category in ("appearance", "preferences", "advanced", "general"):
            self.viewmodel.reset_category(category)
        self.viewmodel.load()
        self._rebuild_controls_from_state()

    def _rebuild_controls_from_state(self) -> None:
        "()""Re-sync control widgets after reset/load (simplest: rebuild page)."""
        for child in self.winfo_children():
            child.destroy()
        self._build_header()
        self._build_tabs()
        self._bind_status()

    def cleanup(self) -> None:
        pass
