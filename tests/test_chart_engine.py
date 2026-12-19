"""Headless verification for the chart animation engine.

Proves the tween contract from docs/decisions/0001-chart-rendering-engine.md:
eased progress sweeps 0 -> 1, on_done fires exactly once, cancel stops
updates, and a raising callback is contained. All timing is driven by an
injected clock + captured scheduler - no display required.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from genestudio.ui.components.chart_engine.animation import (
    EASE_IN_OUT,
    EASE_OUT_CUBIC,
    LINEAR,
    AnimationScheduler,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, ms):
        self.now += ms / 1000.0


class FakeScheduler:
    """Captures (delay_ms, callback) pairs; tests pump them manually."""

    def __init__(self):
        self.pending = []

    def __call__(self, ms, fn):
        self.pending.append((ms, fn))

    def pump_all(self):
        """Run every pending callback once (one animation frame)."""
        batch, self.pending = self.pending, []
        for _, fn in batch:
            fn()


@pytest.fixture
def rig():
    clock, sched = FakeClock(), FakeScheduler()
    return clock, sched, AnimationScheduler(clock=clock, scheduler=sched)


def test_tween_sweeps_progress_to_one(rig):
    clock, sched, anim = rig
    seen = []
    done = []
    anim.tween(100, seen.append, easing=LINEAR, on_done=lambda: done.append(True))

    assert seen and seen[0] == pytest.approx(0.0, abs=0.05)
    while sched.pending:
        clock.advance(16)
        sched.pump_all()

    assert seen[-1] == pytest.approx(1.0)
    assert done == [True]
    assert anim.active_count == 0


def test_easing_is_monotonic_and_bounded(rig):
    clock, sched, anim = rig
    seen = []
    anim.tween(100, seen.append, easing=EASE_OUT_CUBIC)
    while sched.pending:
        clock.advance(16)
        sched.pump_all()
    assert all(0.0 <= v <= 1.0 for v in seen)
    assert seen == sorted(seen)
    # ease-out: early progress exceeds linear
    assert seen[len(seen) // 4] > 0.25


def test_cancel_stops_updates(rig):
    clock, sched, anim = rig
    seen = []
    anim_id = anim.tween(1000, seen.append)
    clock.advance(16)
    sched.pump_all()
    anim.cancel(anim_id, "test")
    clock.advance(100)
    sched.pump_all()
    count_after_cancel = len(seen)
    clock.advance(5000)
    sched.pump_all()
    assert len(seen) == count_after_cancel


def test_raising_callback_is_contained(rig):
    clock, sched, anim = rig
    calls = []

    def bad(_t):
        calls.append(1)
        raise RuntimeError("boom")

    anim_id = anim.tween(100, bad)
    clock.advance(16)
    sched.pump_all()
    assert anim_id not in [t.anim_id for t in anim._tweens.values()]
    assert anim.active_count == 0


def test_cancel_all_empties(rig):
    _clock, _sched, anim = rig
    anim.tween(100, lambda t: None)
    anim.tween(200, lambda t: None)
    anim.cancel_all("destroy")
    assert anim.active_count == 0


# ---------------------------------------------------------------- WS-9 audit

EASINGS = [LINEAR, EASE_OUT_CUBIC, EASE_IN_OUT]


@given(easing=st.sampled_from(EASINGS),
       ts=st.lists(st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
                   min_size=2, max_size=60))
@settings(max_examples=30, deadline=None)
def test_easing_contract(easing, ts):
    """Learning test (WS-9 audit): every shipped easing must map [0,1]->[0,1],
    be monotonic non-decreasing, and hit both endpoints. The old EASE_IN_OUT
    piecewise had a derivative kink at t=0.5 (1.5 vs 3.0); smoothstep is C1."""
    ts = sorted(ts)
    values = [easing(t) for t in ts]
    assert all(0.0 <= v <= 1.0 for v in values)
    from itertools import pairwise
    assert all(b >= a for a, b in pairwise(values))
    assert easing(0.0) == pytest.approx(0.0)
    assert easing(1.0) == pytest.approx(1.0)
