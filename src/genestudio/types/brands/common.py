"""Tier 2 - shared scalar brands used across domains.

Brands whose meaning is not owned by one entity: counts, error text.
"""

from __future__ import annotations

from typing import NewType

from genestudio.types.primitives import (
    NonEmptyString,
    NonNegativeIntNumber,
    parse_non_empty_string,
    parse_non_negative_int,
)

# A non-negative count (sequence_count, analysis_count, failed_attempts).
EntityCount = NewType("EntityCount", NonNegativeIntNumber)

# Human-facing failure text carried in result channels and error fields.
ErrorMessage = NewType("ErrorMessage", NonEmptyString)


def parse_entity_count(raw: int) -> EntityCount:
    """Creation point: integer >= 0."""
    return EntityCount(parse_non_negative_int(raw))


def parse_error_message(raw: str) -> ErrorMessage:
    """Creation point: non-empty failure text."""
    return ErrorMessage(parse_non_empty_string(raw))


__all__ = [
    "EntityCount",
    "ErrorMessage",
    "parse_entity_count",
    "parse_error_message",
]
