"""Tier 1 - number primitive family.

Owns the generic visible numeric states: integer-ness, sign, range, and
float finiteness. Python keeps ``int`` and ``float`` as distinct raw
types, so kind is already visible; these refinements add sign/range.

Edge cases decided once here: ``bool`` is rejected as a number (it is an
``int`` subclass in Python), ``NaN``/``±Infinity`` are not finite floats,
``-0.0`` compares equal to ``0.0`` and is accepted wherever ``0.0`` is.

Policy: **reject** - creation points raise ``ValueError``.
"""

from __future__ import annotations

from typing import NewType

# Plain owners - neutral aliases, no rules attached.
IntNumber = NewType("IntNumber", int)
FloatNumber = NewType("FloatNumber", float)
QualityScore = NewType("QualityScore", float)  # 0.0-1.0 unvalidated score (any policy)

# Sign/range refinements - each narrows the previous and adds one rule.
PositiveIntNumber = NewType("PositiveIntNumber", IntNumber)        # >= 1
NonNegativeIntNumber = NewType("NonNegativeIntNumber", IntNumber)  # >= 0
Percentage = NewType("Percentage", FloatNumber)                    # 0.0 - 100.0
NonNegativeFloatNumber = NewType("NonNegativeFloatNumber", FloatNumber)  # >= 0.0, finite


def _reject_bool(raw: object, kind: str) -> None:
    if isinstance(raw, bool):
        raise ValueError(f"{kind} must be a number, not bool")


def parse_positive_int(raw: int) -> PositiveIntNumber:
    """Creation point: integer >= 1."""
    _reject_bool(raw, "PositiveIntNumber")
    if raw < 1:
        raise ValueError(f"PositiveIntNumber must be >= 1, got {raw}")
    return PositiveIntNumber(IntNumber(raw))


def parse_non_negative_int(raw: int) -> NonNegativeIntNumber:
    """Creation point: integer >= 0."""
    _reject_bool(raw, "NonNegativeIntNumber")
    if raw < 0:
        raise ValueError(f"NonNegativeIntNumber must be >= 0, got {raw}")
    return NonNegativeIntNumber(IntNumber(raw))


def parse_percentage(raw: float) -> Percentage:
    """Creation point: finite float in [0.0, 100.0]."""
    _reject_bool(raw, "Percentage")
    value = float(raw)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("Percentage must be finite")
    if not 0.0 <= value <= 100.0:
        raise ValueError(f"Percentage must be in [0.0, 100.0], got {raw}")
    return Percentage(FloatNumber(value))


def parse_non_negative_float(raw: float) -> NonNegativeFloatNumber:
    """Creation point: finite float >= 0.0."""
    _reject_bool(raw, "NonNegativeFloatNumber")
    value = float(raw)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("NonNegativeFloatNumber must be finite")
    if value < 0.0:
        raise ValueError(f"NonNegativeFloatNumber must be >= 0.0, got {raw}")
    return NonNegativeFloatNumber(FloatNumber(value))


__all__ = [
    "FloatNumber",
    "IntNumber",
    "NonNegativeFloatNumber",
    "NonNegativeIntNumber",
    "Percentage",
    "PositiveIntNumber",
    "QualityScore",
    "parse_non_negative_float",
    "parse_non_negative_int",
    "parse_percentage",
    "parse_positive_int",
]
