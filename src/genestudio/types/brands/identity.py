"""Tier 2 - identity brands.

Every persisted entity id is nominal so an ``AccountId`` can never be
passed where a ``ProjectId`` is expected. Construction MUST go through
the ``make_*`` functions - never ``Brand(x)`` at call sites.

Python 3.11 ceiling: ``typing.NewType`` is used for nominal identity at
zero runtime cost. Upgrade path to PEP 695 ``type X = ...`` when the
runtime allows.
"""

from __future__ import annotations

from typing import NewType

AccountId = NewType("AccountId", int)
SequenceId = NewType("SequenceId", int)
ProjectId = NewType("ProjectId", int)
AnalysisId = NewType("AnalysisId", int)


def _positive_id(raw: int, kind: str) -> None:
    """Shared positivity check for all id creation points."""
    if raw <= 0:
        raise ValueError(f"{kind} must be positive, got {raw}")


def make_account_id(raw: int) -> AccountId:
    """Single creation point for AccountId (must be positive)."""
    _positive_id(raw, "AccountId")
    return AccountId(raw)


def make_sequence_id(raw: int) -> SequenceId:
    """Single creation point for SequenceId (must be positive)."""
    _positive_id(raw, "SequenceId")
    return SequenceId(raw)


def make_project_id(raw: int) -> ProjectId:
    """Single creation point for ProjectId (must be positive)."""
    _positive_id(raw, "ProjectId")
    return ProjectId(raw)


def make_analysis_id(raw: int) -> AnalysisId:
    """Single creation point for AnalysisId (must be positive)."""
    _positive_id(raw, "AnalysisId")
    return AnalysisId(raw)


__all__ = [
    "AccountId",
    "AnalysisId",
    "ProjectId",
    "SequenceId",
    "make_account_id",
    "make_analysis_id",
    "make_project_id",
    "make_sequence_id",
]
