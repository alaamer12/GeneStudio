"""ChartCanvas - the single matplotlib substrate for all chart types.

Owns Figure/Axes/FigureCanvasTkAgg plus:
- theme adapter (dark/light via ``apply_theme``)
- blit fast-path helpers (``begin_blit``/``blit_update``)
- hover crosshair + clamped tooltip (``enable_hover``)
- click selection callback, mouse-wheel zoom, legend click-toggle
- toolbar buttons: reset view, zoom in/out, export PNG/SVG/PDF
- ``animate()`` tween passthrough honoring ``reduced_motion``
- full teardown via ``close()`` (cancels tweens, disconnects events,
  releases the figure)

See docs/decisions/0001-chart-rendering-engine.md.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import customtkinter as ctk
import matplotlib
import matplotlib.pyplot  # registers pyplot submodule for figure cleanup

matplotlib.use("TkAgg")
import contextlib

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from genestudio.platform.logger import get_logger
from genestudio.ui.components.chart_engine.animation import AnimationScheduler
from genestudio.ui.theme_manager import get_font

_ZOOM_FACTOR = 0.8
_EXPORT_FORMATS = {"png", "svg", "pdf"}


class ChartCanvas(ctk.CTkFrame):
    """Embeddable animated chart surface. Subclass CTkFrame; pack it."""

    def __init__(
        self,
        parent: Any,
        *,
        projection: str | None = None,
        figsize: tuple[float, float] = (8, 6),
        dpi: int = 100,
        dark: bool = True,
        toolbar: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(parent, **kwargs)
        self._dark = dark
        self._logger = get_logger("ChartCanvas")

        # Theme face color before first draw so there is no white flash
        face = self._facecolor(dark)
        self.figure = Figure(figsize=figsize, dpi=dpi, facecolor=face)
        if projection == "3d":
            self.ax = self.figure.add_subplot(111, projection="3d")
        else:
            self.ax = self.figure.add_subplot(111)
        self._apply_axes_theme()

        self.canvas = FigureCanvasTkAgg(self.figure, self)
        self.canvas.draw_idle()
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True)

        # Animation + interaction state
        self.scheduler = AnimationScheduler(self)
        self._reduced_motion = self._load_reduced_motion()
        self._crosshair_v: Any = None
        self._crosshair_h: Any = None
        self._tooltip: ctk.CTkLabel | None = None
        self.hover_enabled = False
        self.hover_formatter: Callable[[float, float], str] | None = None
        self.click_callback: Callable[[Any], None] | None = None
        self._pan_anchor: tuple[float, float] | None = None
        self._mpl_cids: list[Any] = []
        self._destroyed = False

        if toolbar:
            self._build_toolbar()

        self._bind_canvas_events()

    # ------------------------------------------------------------------ theme

    @staticmethod
    def _facecolor(dark: bool) -> str:
        return "#1e1e1e" if dark else "#ffffff"

    def _apply_axes_theme(self) -> None:
        bg = fg = None
        try:
            from genestudio.ui.theme_manager import get_theme_manager

            tm = get_theme_manager()
            # get_color returns (light, dark) - pick the active mode's value.
            bg_pair = tm.get_color("background")
            fg_pair = tm.get_color("text")
            bg = bg_pair[1] if self._dark else bg_pair[0]
            fg = fg_pair[1] if self._dark else fg_pair[0]
        except Exception:
            pass
        self.ax.set_facecolor(bg or self._facecolor(self._dark))
        for spine in self.ax.spines.values():
            spine.set_color("#666666" if self._dark else "#cccccc")
        self.ax.tick_params(colors=fg or ("#dddddd" if self._dark else "#333333"))
        self.ax.xaxis.label.set_color(fg or "#dddddd")
        self.ax.yaxis.label.set_color(fg or "#dddddd")
        self.ax.title.set_color(fg or "#dddddd")

    def apply_theme(self, dark: bool) -> None:
        """Re-theme figure + axes; call after theme switches."""
        self._dark = dark
        self.figure.set_facecolor(self._facecolor(dark))
        self._apply_axes_theme()
        self.redraw()

    # ------------------------------------------------------------------ draw

    def redraw(self) -> None:
        if self._destroyed:
            return
        self.canvas.draw_idle()

    def blit_setup(self) -> Any:
        """Cache static background; returns (bg_cache, animated_artists).

        Usage::
            bg = self.blit_setup()
            ...mutate artists...
            self.blit_update(bg, artists)
        """
        self.canvas.draw()
        bg = self.canvas.copy_from_bbox(self.ax.bbox)
        return bg, []

    def blit_update(self, bg: Any, artists: list[Any] | None = None) -> None:
        if self._destroyed:
            return
        self.canvas.restore_region(bg)
        for artist in artists or []:
            self.ax.draw_artist(artist)
        self.canvas.blit(self.ax.bbox)

    # ------------------------------------------------------------------ animation

    def animate(
        self,
        duration_ms: float,
        update: Callable[[float], None],
        *,
        easing: Callable[[float], float] | None = None,
        on_done: Callable[[], None] | None = None,
        chart_name: str = "chart",
    ) -> str:
        """Run a tween honoring the ``reduced_motion`` setting.

        With reduced motion the final frame is applied immediately and
        no tween is scheduled.
        """
        if self._reduced_motion:
            update(1.0)
            self.redraw()
            if on_done:
                on_done()
            return "reduced-motion"
        from genestudio.ui.components.chart_engine.animation import EASE_OUT_CUBIC

        def _step(t: float) -> None:
            update(t)
            self.redraw()

        return self.scheduler.tween(
            duration_ms,
            _step,
            easing=easing or EASE_OUT_CUBIC,
            on_done=on_done,
            chart_name=chart_name,
        )

    def _load_reduced_motion(self) -> bool:
        try:
            from genestudio.services.session import get_session
            from genestudio.services.settings_service import SettingsService

            svc = SettingsService(get_session().account_id)
            return svc.get_bool_setting("reduced_motion", False)
        except Exception:
            return False

    # ------------------------------------------------------------------ interactions

    def enable_hover(self, formatter: Callable[[float, float], str] | None = None) -> None:
        """Show crosshair + clamped tooltip following the cursor."""
        self.hover_enabled = True
        if formatter is not None:
            self.hover_formatter = formatter
        if self._crosshair_v is None:
            self._crosshair_v = self.ax.axvline(-1, color="#888888", lw=0.8, animated=True)
            self._crosshair_h = self.ax.axhline(-1, color="#888888", lw=0.8, animated=True)
            for line in (self._crosshair_v, self._crosshair_h):
                line.set_visible(False)
        self.redraw()

    def _ensure_tooltip(self) -> ctk.CTkLabel:
        if self._tooltip is None:
            self._tooltip = ctk.CTkLabel(
                self,
                text="",
                fg_color=("#2b2b2b", "#e8e8e8"),
                text_color=("#dddddd", "#222222"),
                corner_radius=6,
                font=get_font("monospace", size=10),
            )
            self._tooltip.lift()
        return self._tooltip

    def _on_motion(self, event: Any) -> None:
        # Middle-button drag pans the axes
        if event.button == 2 and self._pan_anchor is not None and event.inaxes == self.ax:
            if event.xdata is not None and event.ydata is not None:
                dx = event.xdata - self._pan_anchor[0]
                dy = event.ydata - self._pan_anchor[1]
                x0, x1 = self.ax.get_xlim()
                y0, y1 = self.ax.get_ylim()
                self.ax.set_xlim(x0 - dx, x1 - dx)
                self.ax.set_ylim(y0 - dy, y1 - dy)
                self._pan_anchor = (event.xdata, event.ydata)
                self.canvas.draw_idle()
            return
        if event.inaxes != self.ax or event.xdata is None:
            if self._crosshair_v is not None:
                self._crosshair_v.set_visible(False)
                self._crosshair_h.set_visible(False)
            if self._tooltip is not None:
                self._tooltip.place_forget()
            return
        if self._crosshair_v is not None:
            self._crosshair_v.set_xdata(event.xdata)
            self._crosshair_h.set_ydata(event.ydata)
            self._crosshair_v.set_visible(True)
            self._crosshair_h.set_visible(True)
        if self.hover_formatter is not None:
            tip = self._ensure_tooltip()
            tip.configure(text=self.hover_formatter(event.xdata, event.ydata))
            # Clamp tooltip inside the widget bounds
            w = self.winfo_width()
            h = self.winfo_height()
            tip.update_idletasks()
            tw, th = tip.winfo_reqwidth(), tip.winfo_reqheight()
            x = min(max(event.x + 12, 0), max(w - tw - 4, 0))
            y = min(max(event.y - th - 8, 0), max(h - th - 4, 0))
            tip.place(x=x, y=y)
        self.canvas.blit(self.ax.bbox) if self._crosshair_v is not None else self.canvas.draw_idle()

    def _on_click(self, event: Any) -> None:
        if event.button == 2 and event.inaxes == self.ax:
            self._pan_anchor = (event.xdata, event.ydata)
            return
        if self.click_callback is not None and event.inaxes == self.ax:
            try:
                self.click_callback(event)
            except Exception as e:
                self._logger.warning("chart click callback error: %s", e)

    def _on_scroll(self, event: Any) -> None:
        if event.inaxes != self.ax:
            return
        self._zoom_at(event.xdata, event.ydata, 1 / _ZOOM_FACTOR if event.button == "up" else _ZOOM_FACTOR)

    def _zoom_at(self, x: float, y: float, factor: float) -> None:
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()
        cx = x if x0 <= x <= x1 else (x0 + x1) / 2
        cy = y if y0 <= y <= y1 else (y0 + y1) / 2
        self.ax.set_xlim(cx + (x0 - cx) * factor, cx + (x1 - cx) * factor)
        self.ax.set_ylim(cy + (y0 - cy) * factor, cy + (y1 - cy) * factor)
        self.redraw()

    def _on_legend_pick(self, event: Any) -> None:
        """Click a legend entry toggles its artist's visibility."""
        if event is None or event.artist is None:
            return
        artist = event.artist
        vis = not artist.get_visible()
        artist.set_visible(vis)
        if hasattr(artist, "line"):
            artist.line.set_visible(vis)
        if hasattr(artist, "texts"):
            for t in artist.texts:
                t.set_alpha(0.35 if not vis else 1.0)
        self.redraw()

    def _bind_canvas_events(self) -> None:
        c = self.canvas.mpl_connect
        self._mpl_cids = [
            c("motion_notify_event", cast(Any, self._on_motion)),
            c("button_press_event", self._on_click),
            c("button_release_event", lambda e: setattr(self, "_pan_anchor", None)),
            c("scroll_event", self._on_scroll),
            c("pick_event", self._on_legend_pick),
        ]
        self.canvas_widget.bind("<Destroy>", self._on_widget_destroy, add="+")

    def _on_widget_destroy(self, _event: Any = None) -> None:
        if _event is not None and _event.widget is not self.canvas_widget:
            return
        self.close()

    # ------------------------------------------------------------------ toolbar

    def _build_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, height=34, fg_color="transparent")
        bar.pack(fill="x", padx=4, pady=(2, 0), side="bottom")

        def btn(text: Any, cmd: Any) -> None:
            b = ctk.CTkButton(bar, text=text, width=64, height=24,
                              font=get_font("default", size=10), command=cmd)
            b.pack(side="left", padx=2)

        btn("Zoom +", lambda: self._zoom_at(*self._center(), 0.7))
        btn("Zoom -", lambda: self._zoom_at(*self._center(), 1.4))
        btn("Reset", self.reset_view)
        btn("PNG", lambda: self.export("chart.png", "png"))
        btn("SVG", lambda: self.export("chart.svg", "svg"))

    def _center(self) -> tuple[float, float]:
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()
        return (x0 + x1) / 2, (y0 + y1) / 2

    def reset_view(self) -> None:
        self.ax.relim()
        self.ax.autoscale_view()
        self.redraw()

    # ------------------------------------------------------------------ export

    def export(self, path: str | Path, fmt: str = "png", **kwargs: Any) -> Path:
        """Save figure; returns the written path. fmt: png|svg|pdf."""
        fmt = fmt.lower().lstrip(".")
        if fmt not in _EXPORT_FORMATS:
            raise ValueError(f"unsupported export format {fmt!r}")
        out = Path(path)
        self.figure.savefig(out, format=fmt, bbox_inches="tight", **kwargs)
        self._logger.info("chart.export path=%s format=%s", out, fmt)
        return out

    # ------------------------------------------------------------------ teardown

    def close(self) -> None:
        """Idempotent full teardown: tweens, events, figure."""
        if self._destroyed:
            return
        self._destroyed = True
        self.scheduler.cancel_all("destroy")
        for cid in self._mpl_cids:
            with contextlib.suppress(Exception):
                self.canvas.mpl_disconnect(cid)
        self._mpl_cids.clear()
        with contextlib.suppress(Exception):
            matplotlib.pyplot.close(self.figure)
