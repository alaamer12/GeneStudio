"""AnimationScheduler - .after()-driven tween engine with injectable clock.

Drives arbitrary ``on_update(eased_progress)`` callbacks at ~60 fps using
the widget's ``after`` loop. The clock and scheduler callable are
injectable so tests can step frames deterministically without a display.

Lifecycle is logged at DEBUG per the verification contract in
docs/decisions/0001-chart-rendering-engine.md:
``chart.animation.start`` / ``.frame`` / ``.done`` / ``.cancel``.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from typing import Any

from genestudio.platform.logger import get_logger

EASE_OUT_CUBIC = lambda t: 1 - (1 - t) ** 3  # noqa: E731
EASE_IN_OUT = lambda t: t * t * (3 - 2 * t) if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2  # noqa: E731
LINEAR = lambda t: t  # noqa: E731

DEFAULT_FRAME_MS = 16  # ~60 fps


class _Tween:
    __slots__ = (
        "anim_id",
        "dead",
        "deadline",
        "duration",
        "easing",
        "last_log",
        "on_done",
        "on_update",
        "start",
    )

    def __init__(self, anim_id, duration_ms, on_update, on_done, easing, start):
        self.anim_id = anim_id
        self.duration = max(duration_ms, 1.0)
        self.on_update = on_update
        self.on_done = on_done
        self.easing = easing
        self.start = start
        self.deadline = start + self.duration / 1000.0
        self.last_log = 0.0
        self.dead = False


class AnimationScheduler:
    """Owns live tweens; one per widget/chart. Cancel-all on destroy."""

    def __init__(
        self,
        widget: Any = None,
        *,
        clock: Callable[[], float] = time.monotonic,
        scheduler: Callable[[int, Callable[[], None]], Any] | None = None,
        frame_ms: int = DEFAULT_FRAME_MS,
    ) -> None:
        self._widget = widget
        self._clock = clock
        self._frame_ms = frame_ms
        self._tweens: dict[str, _Tween] = {}
        self._pending_handles: dict[str, Any] = {}
        if scheduler is not None:
            self._schedule = scheduler
        elif widget is not None:
            self._schedule = lambda ms, fn: widget.after(int(ms), fn)
        else:
            # Headless fallback: schedule becomes a no-op unless pump() is used
            self._schedule = lambda ms, fn: None
        self._logger = get_logger("ChartAnimation")

    # -- public API ---------------------------------------------------------

    def tween(
        self,
        duration_ms: float,
        on_update: Callable[[float], None],
        *,
        easing: Callable[[float], float] = EASE_OUT_CUBIC,
        on_done: Callable[[], None] | None = None,
        anim_id: str | None = None,
        chart_name: str = "chart",
    ) -> str:
        """Start a tween; ``on_update`` receives eased progress in [0, 1]."""
        anim_id = anim_id or uuid.uuid4().hex[:8]
        now = self._clock()
        tween = _Tween(anim_id, duration_ms, on_update, on_done, easing, now)
        self._tweens[anim_id] = tween
        self._logger.debug(
            "chart.animation.start id=%s chart=%s duration_ms=%s",
            anim_id, chart_name, duration_ms,
        )
        self._tick(anim_id, chart_name)
        return anim_id

    def cancel(self, anim_id: str, reason: str = "cancel") -> None:
        tween = self._tweens.pop(anim_id, None)
        if tween is not None and not tween.dead:
            tween.dead = True
            self._logger.debug(
                "chart.animation.cancel id=%s reason=%s", anim_id, reason
            )

    def cancel_all(self, reason: str = "destroy") -> None:
        for anim_id in list(self._tweens):
            self.cancel(anim_id, reason)

    @property
    def active_count(self) -> int:
        return len(self._tweens)

    # -- internals ------------------------------------------------------------

    def _tick(self, anim_id: str, chart_name: str = "chart") -> None:
        tween = self._tweens.get(anim_id)
        if tween is None or tween.dead:
            return
        now = self._clock()
        raw = min((now - tween.start) / (tween.duration / 1000.0), 1.0)
        eased = max(0.0, min(1.0, tween.easing(raw)))

        try:
            tween.on_update(eased)
        except Exception as e:  # a bad tween must not kill the UI loop
            self._logger.warning("chart.animation.frame error id=%s: %s", anim_id, e)
            self.cancel(anim_id, "error")
            return

        if raw < 1.0:
            if now - tween.last_log > 0.25:
                self._logger.debug(
                    "chart.animation.frame id=%s t=%.2f", anim_id, eased
                )
                tween.last_log = now
            self._schedule(self._frame_ms, lambda: self._tick(anim_id, chart_name))
        else:
            self._tweens.pop(anim_id, None)
            tween.dead = True
            self._logger.debug("chart.animation.done id=%s", anim_id)
            if tween.on_done:
                try:
                    tween.on_done()
                except Exception as e:
                    self._logger.warning("chart.animation.done callback error: %s", e)
