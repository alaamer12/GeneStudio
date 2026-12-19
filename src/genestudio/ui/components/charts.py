"""Chart components for data visualization.

All chart classes delegate figure/canvas/animation lifecycle to
``ui.components.chart_engine.ChartCanvas`` (decision 0001) and animate their
initial draw-in via the engine's tween scheduler.
"""

from typing import Any

import customtkinter as ctk
import numpy as np
from matplotlib.patches import Wedge

from genestudio.ui.components.chart_engine import ChartCanvas

_PALETTE = ["#3B8ED0", "#E76F51", "#2A9D8F", "#E9C46A",
            "#8AB17D", "#B56576", "#6D9DC5", "#C1666B"]


def _text_color(dark: bool) -> str:
    return "#dddddd" if dark else "#333333"


def _fractions(values: Any) -> np.ndarray | None:
    arr: np.ndarray = np.asarray(values, dtype=float)
    total: float = float(arr.sum())
    if arr.size == 0 or total <= 0:
        return None
    return arr / total


class _BaseChart(ctk.CTkFrame):
    """Shared plumbing: owns a ChartCanvas and redraw entry point."""

    def __init__(self, parent: Any, figsize: Any = (6, 6), **kwargs: Any) -> None:
        super().__init__(parent, **kwargs)
        self.chart = ChartCanvas(self, figsize=figsize, toolbar=True)
        self.chart.pack(fill="both", expand=True)
        # Compatibility aliases for legacy callers
        self.figure = self.chart.figure
        self.ax = self.chart.ax
        self.canvas = self.chart.canvas

    def redraw(self) -> None:
        self.chart.redraw()


class PieChart(_BaseChart):
    """Pie chart component with draw-in animation."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, figsize=(6, 6), **kwargs)

    def plot(self, labels: Any, values: Any, title: Any = "") -> None:
        """Create pie chart animated wedge-by-wedge."""
        fractions = _fractions(values)
        if fractions is None:
            self.ax.clear()
            self.ax.set_title(title)
            self.redraw()
            return
        bounds = np.concatenate([[0.0], np.cumsum(fractions)])
        dark = self.chart._dark

        def render(progress: float) -> None:
            self.ax.clear()
            for i, frac in enumerate(fractions):
                span = frac * progress
                if span <= 0:
                    continue
                start = 90 + 360 * bounds[i]
                end = start + 360 * span
                self.ax.add_patch(Wedge((0, 0), 1, start, end,
                                        facecolor=_PALETTE[i % len(_PALETTE)]))
                mid = np.deg2rad(start + (end - start) / 2)
                self.ax.annotate(
                    labels[i] if i < len(labels) else "",
                    xy=(1.15 * np.cos(mid), 1.15 * np.sin(mid)),
                    ha="center", va="center", fontsize=9,
                    color=_text_color(dark),
                )
            self.ax.set_title(title)
            self.ax.set_aspect("equal")

        self.chart.animate(450, render, chart_name="pie")


class DonutChart(_BaseChart):
    """Donut chart component with draw-in animation."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, figsize=(6, 6), **kwargs)

    def plot(self, labels: Any, values: Any, title: Any = "") -> None:
        """Create donut chart animated sweep."""
        fractions = _fractions(values)
        if fractions is None:
            self.ax.clear()
            self.ax.set_title(title)
            self.redraw()
            return
        bounds = np.concatenate([[0.0], np.cumsum(fractions)])
        dark = self.chart._dark

        def render(progress: float) -> None:
            self.ax.clear()
            for i, frac in enumerate(fractions):
                span = frac * progress
                if span <= 0:
                    continue
                start = 90 + 360 * bounds[i]
                end = start + 360 * span
                self.ax.add_patch(Wedge((0, 0), 1, start, end, width=0.5,
                                        facecolor=_PALETTE[i % len(_PALETTE)]))
                mid = np.deg2rad(start + (end - start) / 2)
                self.ax.annotate(
                    labels[i] if i < len(labels) else "",
                    xy=(1.3 * np.cos(mid), 1.3 * np.sin(mid)),
                    ha="center", va="center", fontsize=9,
                    color=_text_color(dark),
                )
            self.ax.set_title(title)
            self.ax.set_aspect("equal")

        self.chart.animate(450, render, chart_name="donut")


class AreaChart(_BaseChart):
    """Area chart component with left-to-right draw-in + hover."""

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, figsize=(8, 6), **kwargs)

    def plot(self, x_data: Any, y_data: Any, title: Any = "", xlabel: Any = "", ylabel: Any = "") -> None:
        """Create area chart animated left-to-right."""
        x = np.asarray(x_data, dtype=float)
        y = np.asarray(y_data, dtype=float)
        if len(x) == 0 or len(y) == 0 or len(x) != len(y):
            self.ax.clear()
            self.ax.set_title(title)
            self.redraw()
            return
        n = len(x)
        ymin, ymax = float(y.min()), float(y.max())
        span = ymax - ymin or 1.0

        def render(progress: float) -> None:
            self.ax.clear()
            upto = max(int(np.ceil(progress * n)), min(2, n))
            xs, ys = x[:upto], y[:upto]
            self.ax.fill_between(xs, ys, alpha=0.5, color="#3B8ED0")
            self.ax.plot(xs, ys, color="#1F6AA5", linewidth=2)
            self.ax.set_xlim(float(x.min()), float(x.max()))
            self.ax.set_ylim(ymin - 0.05 * span, ymax + 0.05 * span)
            self.ax.set_title(title)
            self.ax.set_xlabel(xlabel)
            self.ax.set_ylabel(ylabel)
            self.ax.grid(True, alpha=0.3)

        self.chart.animate(500, render, chart_name="area")
        self.chart.enable_hover(lambda xv, yv: f"x={xv:.3g}  y={yv:.4g}")
