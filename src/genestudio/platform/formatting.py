"""Display formatting - the single authority for values shown to users.

Implements display-architecture §4: every number, date, and byte count that
reaches a widget goes through one of these functions. Ad-hoc ``f"{x:,}"``,
``strftime`` and ``:.2f`` at call sites are prohibited - pick the level
(grouped / compact / exact) per the surface-class table in
``docs/architecture/display-architecture.md`` and let this module render it.

Locale scope (v1): en-US only - Western Arabic numerals, ``,`` grouping,
``%Y-%m-%d`` dates, 24-hour clock. Storage stays ISO-8601; these functions
are display-layer only.
"""

from __future__ import annotations

from datetime import date, datetime

# Written threshold (display-architecture §3): stat surfaces switch to the
# compact level at >= 10,000; tables keep grouped.
COMPACT_THRESHOLD = 10_000


def format_grouped(value: int | float) -> str:
    """L1 grouped: ``1,234,567`` / ``1,234.5`` - full magnitude, readable."""
    if isinstance(value, float):
        return f"{value:,.1f}".rstrip("0").rstrip(".") if value != int(value) else f"{int(value):,}"
    return f"{value:,}"


def format_compact(value: float) -> str:
    """L2 compact: ``1.2M``, ``500K``, ``42`` - about-how-big at a glance."""
    abs_v = abs(value)
    for suffix, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs_v >= div:
            scaled = value / div
            text = f"{scaled:.1f}".rstrip("0").rstrip(".")
            return f"{text}{suffix}"
    return format_grouped(int(value)) if float(value).is_integer() else f"{value:g}"


def format_quantity(value: int | float, unit: str = "", *,
                    compact: bool = False) -> str:
    """Grouped or compact magnitude plus unit: ``1,234 bp`` / ``1.2M bp``."""
    body = format_compact(value) if compact and abs(value) >= COMPACT_THRESHOLD else format_grouped(value)
    return f"{body} {unit}" if unit else body


def format_percent(value: float, decimals: int = 1) -> str:
    """Percentage with fixed decimals: ``42.3%``. Input is 0-100 scale."""
    return f"{value:.{decimals}f}%"


def format_bytes(size: int | float) -> str:
    """SI byte count: ``512 MB``, ``1.5 GB`` (decimal, 1 MB = 1e6 B)."""
    abs_v = abs(size)
    for suffix, div in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if abs_v >= div:
            return f"{size / div:.1f} {suffix}".replace(".0 ", " ")
    return f"{int(size)} B"


def format_date(value: date | datetime | None) -> str:
    """L1 date: ``2026-01-31``; ``None`` renders as an em dash, never blank."""
    if value is None:
        return "—"
    return value.strftime("%Y-%m-%d")


def format_datetime(value: datetime | None) -> str:
    """L1 date+time: ``2026-01-31 14:32`` (24-hour clock)."""
    if value is None:
        return "—"
    return value.strftime("%Y-%m-%d %H:%M")


def format_time(value: datetime | None) -> str:
    """Clock display: ``14:32:05``."""
    if value is None:
        return "—"
    return value.strftime("%H:%M:%S")


__all__ = [
    "COMPACT_THRESHOLD",
    "format_bytes",
    "format_compact",
    "format_date",
    "format_datetime",
    "format_grouped",
    "format_percent",
    "format_quantity",
    "format_time",
]
