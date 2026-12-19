"""Notification center dropdown anchored to the header bell."""

from typing import Any

import customtkinter as ctk

from genestudio.services.notification_service import NotificationService
from genestudio.ui.theme_manager import get_font

_KIND_PREFIX = {
    "info": "ℹ️",  # noqa: RUF001 - intentional UI glyph
    "success": "✅",
    "warning": "⚠️",
    "error": "❌",
}


class NotificationCenter:
    """Popup panel listing recent notifications with mark-read actions."""

    WIDTH = 340
    HEIGHT = 360

    def __init__(self, parent: ctk.CTkFrame,
                 service: NotificationService | None = None,
                 on_changed: Any = None) -> None:
        self.parent = parent
        self.service = service or NotificationService()
        self.on_changed = on_changed
        self._panel: ctk.CTkFrame | None = None
        self._click_id = None
        self._esc_id = None

    # -- open/close ---------------------------------------------------------

    def toggle(self, anchor_x: int, anchor_y: int) -> None:
        if self._panel is not None:
            self._close()
            return
        self._open(anchor_x, anchor_y)

    def _open(self, x: int, y: int) -> None:
        # Parent to the toplevel, not the header: native child windows clip to
        # their parent, so a panel placed inside the 58px header would be
        # clipped invisible. x/y arrive header-relative; convert to
        # toplevel-relative coordinates.
        top = self.parent.winfo_toplevel()
        dx = self.parent.winfo_rootx() - top.winfo_rootx()
        dy = self.parent.winfo_rooty() - top.winfo_rooty()
        self._panel = ctk.CTkFrame(top, width=self.WIDTH,
                                   height=self.HEIGHT, corner_radius=8)
        self._panel.place(x=x + dx, y=y + dy)
        self._panel.lift()
        self._build_content()
        # bind_all is only legal on the Tk root, not on frames. Tk cannot
        # remove a single bind_all funcid, so bind once and let the handlers
        # no-op while the panel is closed.
        if self._click_id is None:
            root = self.parent.winfo_toplevel()
            self._click_id = root.bind_all(
                "<Button-1>", self._outside_click, add="+")
            self._esc_id = root.bind_all(
                "<Escape>", lambda e: self._close(), add="+")

    def _close(self) -> None:
        if self._panel is not None:
            self._panel.destroy()
            self._panel = None

    def _outside_click(self, event: Any) -> None:
        if self._panel is None:
            return
        x, y = event.x_root, event.y_root
        wx, wy = self._panel.winfo_rootx(), self._panel.winfo_rooty()
        ww, wh = self._panel.winfo_width(), self._panel.winfo_height()
        if not (wx <= x <= wx + ww and wy <= y <= wy + wh):
            self._close()

    # -- content --------------------------------------------------------------

    def _build_content(self) -> None:
        assert self._panel is not None
        for child in self._panel.winfo_children():
            child.destroy()

        header = ctk.CTkFrame(self._panel, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 4))
        ctk.CTkLabel(header, text="Notifications",
                     font=get_font("default", weight="bold", size=13)).pack(side="left")
        ctk.CTkButton(header, text="Mark all read", width=90, height=24,
                      font=get_font("default", size=10), fg_color="transparent",
                      text_color="gray",
                      command=self._mark_all_read).pack(side="right")

        try:
            items = self.service.list_notifications(limit=30)
        except Exception:
            items = []

        scroll = ctk.CTkScrollableFrame(self._panel, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=6, pady=4)

        if not items:
            ctk.CTkLabel(scroll, text="No notifications",
                         text_color="gray").pack(pady=30)
            return

        for item in items:
            self._notification_row(scroll, item)

    def _notification_row(self, parent: Any, item: dict[str, Any]) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=2)

        prefix = _KIND_PREFIX.get(item.get("kind", "info"), "ℹ️")  # noqa: RUF001 - intentional UI glyph
        unread = not item.get("read")
        weight = "bold" if unread else "normal"

        text_frame = ctk.CTkFrame(row, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            text_frame,
            text=f"{prefix} {item.get('title', '')}",
            font=get_font("default", weight=weight, size=11), anchor="w",
        ).pack(anchor="w")
        body = item.get("body") or ""
        if body:
            ctk.CTkLabel(text_frame, text=body, font=get_font("default", size=10),
                         text_color="gray", anchor="w",
                         wraplength=self.WIDTH - 80).pack(anchor="w")

        if unread:
            ctk.CTkButton(
                row, text="✓", width=28, height=24,
                font=get_font("default", size=11), fg_color="transparent", text_color="gray",
                command=lambda i=item: self._mark_one(i),
            ).pack(side="right", padx=2)

    def _mark_one(self, item: dict[str, Any]) -> None:
        try:
            self.service.mark_read(item["id"])
        finally:
            self._build_content()
            self._notify_changed()

    def _mark_all_read(self) -> None:
        try:
            self.service.mark_all_read()
        finally:
            self._build_content()
            self._notify_changed()

    def _notify_changed(self) -> None:
        if self.on_changed:
            self.on_changed()
