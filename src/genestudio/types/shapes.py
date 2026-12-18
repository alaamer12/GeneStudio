"""Frozen record shapes built on primitives + brands.

Shapes are the data contracts that cross tier boundaries (DB rows -> domain
models, settings JSON -> config objects). Keep them ``frozen=True, slots=True``
dataclasses per docs/architecture/language-architecture.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from genestudio.types.brands import AccountId, ProjectId, SequenceId


@dataclass(frozen=True, slots=True)
class AccountShape:
    """Shape of an account row as read from persistence."""

    id: AccountId
    name: str
    created_at: str  # ISO-8601; datetime upgrade lands with domain models


@dataclass(frozen=True, slots=True)
class SequenceShape:
    """Shape of a sequence row as read from persistence."""

    id: SequenceId
    project_id: ProjectId | None
    name: str
    length: int
    owner_account_id: AccountId | None


__all__ = ["AccountShape", "SequenceShape"]
