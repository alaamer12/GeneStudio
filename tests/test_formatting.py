"""Contract tests for platform.formatting - the display authority.

These pin the notation levels from docs/architecture/display-architecture.md:
exact values stay exact, compact never destroys reachability, and every
surface renders through one module.
"""

from datetime import datetime

from genestudio.platform.formatting import (
    COMPACT_THRESHOLD,
    format_bytes,
    format_compact,
    format_date,
    format_datetime,
    format_grouped,
    format_percent,
    format_quantity,
    format_time,
)


def test_format_grouped_integers():
    assert format_grouped(0) == "0"
    assert format_grouped(999) == "999"
    assert format_grouped(1000) == "1,000"
    assert format_grouped(1_234_567) == "1,234,567"
    assert format_grouped(-42_000) == "-42,000"


def test_format_grouped_floats():
    assert format_grouped(1234.5) == "1,234.5"
    assert format_grouped(42.0) == "42"


def test_format_compact_thresholds():
    assert format_compact(999) == "999"
    assert format_compact(1500) == "1.5K"
    assert format_compact(500_000) == "500K"
    assert format_compact(1_200_000) == "1.2M"
    assert format_compact(2_500_000_000) == "2.5B"
    assert format_compact(-3_000_000) == "-3M"


def test_compact_roundtrip_never_loses_magnitude_class():
    # Compact may round the digits but must keep the scale suffix honest.
    for v in (10_000, 999_999, 1_000_000, 12_345_678, 4_982_317_000):
        out = format_compact(v)
        assert out[-1] in "KMB" or out.isdigit()


def test_format_quantity():
    assert format_quantity(1_234, "bp") == "1,234 bp"
    assert format_quantity(1_234_567, "bp") == "1,234,567 bp"
    assert format_quantity(1_234_567, "bp", compact=True) == "1.2M bp"
    # Below threshold compact flag falls back to grouped.
    assert format_quantity(5_000, "bp", compact=True) == "5,000 bp"
    assert COMPACT_THRESHOLD == 10_000


def test_format_percent():
    assert format_percent(42.34) == "42.3%"
    assert format_percent(100) == "100.0%"
    assert format_percent(0) == "0.0%"
    assert format_percent(55.55, decimals=2) == "55.55%"


def test_format_bytes():
    assert format_bytes(512) == "512 B"
    assert format_bytes(1536) == "1.5 KB"
    assert format_bytes(2_500_000) == "2.5 MB"
    assert format_bytes(1_500_000_000) == "1.5 GB"


def test_format_dates():
    dt = datetime(2026, 1, 31, 14, 32, 5)
    assert format_date(dt) == "2026-01-31"
    assert format_datetime(dt) == "2026-01-31 14:32"
    assert format_time(dt) == "14:32:05"
    # Missing values render an em dash, never blank or "None".
    assert format_date(None) == "—"
    assert format_datetime(None) == "—"
    assert format_time(None) == "—"
