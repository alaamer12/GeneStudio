# Decision 0001 — Interactive Chart Rendering Engine

- **Status:** Accepted (supersedes the open question in SRS v1.0)
- **Date:** 2026-12-18
- **Context:** Requirement is Recharts-grade interactive, *animated* charts
  inside CustomTkinter. User directive: pick the best working option
  autonomously; internals are not a user concern — the chart must simply
  work and animate.

## Options evaluated

| Option | Animated? | Interactive? | Verdict |
|---|---|---|---|
| **matplotlib OO + `FigureCanvasTkAgg` + blit + custom tween scheduler** | Yes — `.after()` tween engine animates artist properties (bar heights, line draw-in, alpha, path morph) at display rate; blit keeps each frame ~1–3 ms (~700+ fps headroom per mpl benchmarks) | Hover crosshair, clamped tooltip, click-select, zoom/pan, legend toggle — all built on `motion_notify_event`/`button_press_event` | **SELECTED** |
| `tkwry` (wry WebView child in Tk Frame) → real Chart.js/ECharts | Yes (best-in-class JS animation) | Yes | **Rejected for v1** — Alpha, 2 GitHub stars, single maintainer, self-described "not recommended for production", Linux source-only. Revisit trigger: reaches stable 1.x + multi-maintainer + our spike passes 2-week soak test. Would sit behind a feature flag with matplotlib fallback. |
| `pywebview` embedded window | — | — | **Impossible** — maintainer-confirmed cannot embed in Tkinter (issues #405/#1360/#1374) |
| `cefpython3` | — | — | **Impossible** — no CPython 3.11 wheels; project unmaintained |
| `tkinterweb` / `tkhtmlview` | — | — | **Impossible for JS charts** — no JavaScript engine |
| `ctkchart` (PyPI, MIT) | Yes (live line updates) | Partial — line charts only | **Rejected** — covers ~10% of required chart types (no heatmap/3D/pie/export); adds a second chart stack to maintain |
| Pure `tkinter.Canvas` chart kit | Yes | Would need full reimplementation of axes/legends/tooltips/zoom for 9+ chart types | **Rejected** — highest effort, weakest scientific output (no heatmap/3D/export path) |
| `plotly`/`bokeh` + kaleido | Static export only | Requires webview for interactivity — same embedding wall | **Rejected** |

## Decision

**One engine, matplotlib-based:** `ui/components/charts/` (post-migration
path; `views/components/charts/` pre-migration).

- `ChartCanvas` — owns `Figure`/`Axes`/`FigureCanvasTkAgg`, blit pipeline
  (`copy_from_bbox`/`restore_region`, `animated=True` artists), hover
  controller, clamped CTk tooltip, click-select, zoom/pan/reset, legend
  toggles, theme adapter, PNG/SVG/PDF export, `plt.close` lifecycle.
- `AnimationScheduler` — `.after()`-driven tween engine (ease-out cubic)
  over artist properties; **injectable clock** for deterministic headless
  tests; cancel-on-destroy; honors `reduced_motion` setting (instant render).
- `LiveChart` — **not** a separate stack: real-time mode reuses `ChartCanvas`
  with throttled blit updates (blitting is the canonical fast path for
  live matplotlib — measured ~175 fps naive→blit, ~700+ fps optimized).

Rationale: single substrate covers every required chart type (line, bar,
scatter, heatmap, pie/donut, 3D surface/scatter, composition, distribution)
with one interaction/animation/theme/export implementation. The "matplotlib
animation is slow" reputation comes from `pyplot`/`FuncAnimation` misuse —
full-figure `draw()` per frame — not from the engine; the OO + blit + tween
design is the documented fast path.

## Animation verification contract (how we prove "it animates")

1. `AnimationScheduler` emits structured lifecycle logs at DEBUG:
   `chart.animation.start id=<uuid> chart=<name> duration_ms=<n>` →
   `chart.animation.frame t=<eased> ` → `chart.animation.done` /
   `chart.animation.cancel reason=<destroy|nav|setting>`.
   Verifiable via `caplog`/`assertLogs` in tests and `logs/app.log` in
   production debugging.
2. Headless test steps the scheduler's injectable clock frame-by-frame and
   asserts artist property interpolation (e.g., bar height 0→value,
   alpha 0→1) and exact frame counts — no display required.
3. GUI smoke test (`pytest.mark.gui`) mounts a chart, triggers update,
   asserts `.after()` chain registered and cancelled on destroy.
4. NFR-4 budget: ≥30 fps effective during hover/animation on mid-range
   hardware — measured in WS-5 prototype before pages migrate.

## Consequences

- No new runtime dependency (matplotlib already pinned `>=3.11.2,<4`).
- `ctkchart` stays out of `pyproject.toml` unless the WS-5 spike proves a
  gap the engine can't cover.
- If tkwry matures, charts become a swappable seam (`ui/components/charts/`
  is the only import site) — dashboard "JS-grade" animations become a
  flagged experiment, not a rewrite.
