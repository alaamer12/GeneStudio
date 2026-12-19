"""ViewModel for the Settings page.

Stages control values as pending changes; ``save()`` flushes them through
``SettingsService`` (typed setters) and applies appearance settings live.
"""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any, ClassVar

from genestudio.services.settings_service import SettingsService
from genestudio.ui.viewmodels.base_viewmodel import BaseViewModel

# Page control -> (settings key, kind)
SETTING_KEYS: dict[str, tuple[str, str]] = {
    "theme": ("theme", "string"),
    "color_scheme": ("color_scheme", "string"),
    "font_size": ("font_size", "int"),
    "font_family": ("font_family", "string"),
    "auto_save": ("auto_save", "bool"),
    "auto_save_interval": ("auto_save_interval", "int"),
    "show_line_numbers": ("show_line_numbers", "bool"),
    "word_wrap": ("word_wrap", "bool"),
    "syntax_highlighting": ("syntax_highlighting", "bool"),
    "confirm_deletions": ("confirm_deletions", "bool"),
    "show_tooltips": ("show_tooltips", "bool"),
    "reduced_motion": ("reduced_motion", "bool"),
    "max_threads": ("max_threads", "int"),
    "cache_size_mb": ("cache_size_mb", "int"),
    "debug_mode": ("debug_mode", "bool"),
    "enable_logging": ("enable_logging", "bool"),
    "log_level": ("log_level", "string"),
    "check_updates": ("check_updates", "bool"),
    "session_idle_timeout_minutes": ("session_idle_timeout_minutes", "int"),
    "recent_files_limit": ("recent_files_limit", "int"),
}

# CTK accepts: blue, dark-blue, green, dark-green, orange, dark-orange,
# red, dark-red, violet, dark-violet, slate
_COLOR_THEME_MAP = {
    "blue": "blue",
    "green": "green",
    "purple": "violet",
    "red": "red",
}


class SettingsViewModel(BaseViewModel):
    """State + persistence for every settings-page control."""

    def __init__(self, service: SettingsService | None = None) -> None:
        super().__init__()
        self._service = service or SettingsService()
        self._pending: dict[str, Any] = {}
        self._defaults = self._load_defaults()

    # -- state -----------------------------------------------------------------

    def _initialize_state(self) -> None:
        super()._initialize_state()
        self._state.update({
            "values": {},
            "dirty": False,
            "saving": False,
            "message": None,
            "message_kind": "info",
        })

    def _load_defaults(self) -> dict[str, Any]:
        try:
            path = Path(__file__).resolve().parents[2] / "config" / "default_settings.json"
            if path.exists():
                data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
                return data
        except Exception:
            pass
        return {}

    # -- load -------------------------------------------------------------------

    def load(self) -> None:
        """Read every known key from the service into state."""
        values: dict[str, Any] = {}
        for control_key, (setting_key, kind) in SETTING_KEYS.items():
            if kind == "bool":
                values[control_key] = self._service.get_bool_setting(setting_key, False)
            elif kind == "int":
                values[control_key] = self._service.get_int_setting(setting_key, 0)
            else:
                values[control_key] = self._service.get_string_setting(setting_key, "")
        self._pending.clear()
        self.update_state("values", values, notify=False)
        self.update_state("dirty", False, notify=False)
        self.notify_observers()

    # -- edits --------------------------------------------------------------------

    def value(self, control_key: str, default: Any = None) -> Any:
        values = self.get_state("values", {})
        if control_key in self._pending:
            return self._pending[control_key]
        return values.get(control_key, default)

    def set_value(self, control_key: str, value: Any) -> None:
        """Stage a change (applied on save)."""
        self._pending[control_key] = value
        self.update_state("dirty", True)

    def is_dirty(self) -> bool:
        return bool(self._pending)

    # -- persistence ----------------------------------------------------------------

    def save(self) -> tuple[bool, str]:
        """Flush pending changes through the service; apply appearance live."""
        if not self._pending:
            return True, "No changes to save"
        self.update_state("saving", True)
        errors: list[str] = []
        try:
            for control_key, value in list(self._pending.items()):
                mapping = SETTING_KEYS.get(control_key)
                if mapping is None:
                    continue
                setting_key, kind = mapping
                category = self._category_for(setting_key)
                try:
                    if kind == "bool":
                        ok, _ = self._service.set_bool_setting(setting_key, bool(value), category)
                    elif kind == "int":
                        ok, _ = self._service.set_int_setting(setting_key, int(value), category)
                    else:
                        ok, _ = self._service.set_string_setting(setting_key, str(value), category)
                    if not ok:
                        errors.append(f"{setting_key}: save failed")
                except Exception as e:
                    errors.append(f"{setting_key}: {e}")

            self._apply_appearance()
            saved = dict(self._pending)
            self._pending.clear()
            values = dict(self.get_state("values", {}))
            values.update(saved)
            self.update_state("values", values, notify=False)
            self.update_state("dirty", False, notify=False)

            if errors:
                self.update_state("message", "; ".join(errors), notify=False)
                self.update_state("message_kind", "error", notify=False)
                return False, "; ".join(errors)
            self.update_state("message", "Settings saved", notify=False)
            self.update_state("message_kind", "success", notify=False)
            return True, "Settings saved"
        finally:
            self.update_state("saving", False)
            self.notify_observers()

    def reset_category(self, category: str) -> tuple[bool, str]:
        """Reset one settings category to packaged defaults, then reload."""
        ok, msg = self._service.reset_settings_to_default(category)
        if ok:
            self.load()
            self.update_state("message", f"{category} settings reset", notify=False)
            self.update_state("message_kind", "success", notify=False)
        else:
            self.update_state("message", str(msg), notify=False)
            self.update_state("message_kind", "error", notify=False)
        self.notify_observers()
        return ok, str(msg)

    def discard(self) -> None:
        """Drop pending changes and reload persisted values."""
        self._pending.clear()
        self.load()

    # -- appearance -----------------------------------------------------------------

    def _apply_appearance(self) -> None:
        """Push theme/color/font changes into CTK + ThemeManager."""
        import customtkinter as ctk

        theme = str(self.value("theme", "dark") or "dark").lower()
        with contextlib.suppress(Exception):
            ctk.set_appearance_mode(theme if theme in ("dark", "light", "system") else "dark")

        scheme = str(self.value("color_scheme", "blue") or "blue").lower()
        with contextlib.suppress(Exception):
            ctk.set_default_color_theme(_COLOR_THEME_MAP.get(scheme, "blue"))

        try:
            from genestudio.ui.theme_manager import get_theme_manager
            get_theme_manager().update_theme(
                default_font_size=int(self.value("font_size", 12) or 12),
            )
        except Exception:
            pass

    # -- helpers ---------------------------------------------------------------------

    _CATEGORY_MAP: ClassVar[dict[str, str]] = {
        "theme": "appearance", "color_scheme": "appearance",
        "font_size": "appearance", "font_family": "appearance",
        "auto_save": "preferences", "auto_save_interval": "preferences",
        "show_line_numbers": "preferences", "word_wrap": "preferences",
        "syntax_highlighting": "preferences", "confirm_deletions": "preferences",
        "show_tooltips": "preferences", "reduced_motion": "preferences",
        "recent_files_limit": "preferences",
        "max_threads": "advanced", "cache_size_mb": "advanced",
        "debug_mode": "advanced", "enable_logging": "advanced",
        "log_level": "advanced", "check_updates": "advanced",
        "session_idle_timeout_minutes": "advanced",
    }

    @classmethod
    def _category_for(cls, setting_key: str) -> str:
        return cls._CATEGORY_MAP.get(setting_key, "general")
