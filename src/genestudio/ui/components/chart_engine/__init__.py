"""Interactive chart engine: animated matplotlib components.

Single substrate for every chart type (decision 0001):
- ``animation.AnimationScheduler`` - injectable-clock tween engine
- ``chart_canvas.ChartCanvas`` - Figure/Axes/canvas owner with blit,
  hover crosshair + clamped tooltip, zoom/pan, legend toggle, theme
  adapter, export, and full teardown
"""

from genestudio.ui.components.chart_engine.animation import AnimationScheduler
from genestudio.ui.components.chart_engine.chart_canvas import ChartCanvas

__all__ = ["AnimationScheduler", "ChartCanvas"]
