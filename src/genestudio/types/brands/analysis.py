"""Tier 2 - analysis-domain brands.

Analysis type/status closed sets and the execution-duration measurement.
Policy: **reject**.
"""

from __future__ import annotations

from typing import Literal, NewType

from genestudio.types.primitives import (
    NonNegativeFloatNumber,
    parse_non_negative_float,
)

# Closed sets.
AnalysisType = Literal[
    "gc_content", "pattern_match", "translation", "reverse_complement",
    "suffix_array", "overlap_graph", "approximate_match", "boyer_moore",
]
ANALYSIS_TYPES: tuple[AnalysisType, ...] = (
    "gc_content", "pattern_match", "translation", "reverse_complement",
    "suffix_array", "overlap_graph", "approximate_match", "boyer_moore",
)

AnalysisStatus = Literal["pending", "running", "completed", "failed"]
ANALYSIS_STATUSES: tuple[AnalysisStatus, ...] = (
    "pending", "running", "completed", "failed")

# Wall-clock execution time in seconds (>= 0, finite).
ExecutionSeconds = NewType("ExecutionSeconds", NonNegativeFloatNumber)


def parse_analysis_type(raw: str) -> AnalysisType:
    """Creation point: one of the closed AnalysisType set."""
    lowered = raw.strip().lower()
    for member in ANALYSIS_TYPES:
        if lowered == member:
            return member
    raise ValueError(f"Analysis type must be one of: {list(ANALYSIS_TYPES)}")


def parse_analysis_status(raw: str) -> AnalysisStatus:
    """Creation point: one of the closed AnalysisStatus set."""
    lowered = raw.strip().lower()
    for member in ANALYSIS_STATUSES:
        if lowered == member:
            return member
    raise ValueError(f"Analysis status must be one of: {list(ANALYSIS_STATUSES)}")


def parse_execution_seconds(raw: float) -> ExecutionSeconds:
    """Creation point: finite seconds >= 0.0."""
    return ExecutionSeconds(parse_non_negative_float(raw))


__all__ = [
    "ANALYSIS_STATUSES",
    "ANALYSIS_TYPES",
    "AnalysisStatus",
    "AnalysisType",
    "ExecutionSeconds",
    "parse_analysis_status",
    "parse_analysis_type",
    "parse_execution_seconds",
]
