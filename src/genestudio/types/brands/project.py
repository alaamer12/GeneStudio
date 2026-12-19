"""Tier 2 - project-domain brands.

Project name/description, the closed project-type and status sets, and
the shared entity counter. Policy: **reject**.
"""

from __future__ import annotations

from typing import Literal, NewType

from genestudio.types.brands.common import EntityCount
from genestudio.types.primitives import NonEmptyString, parse_non_empty_string

# Closed sets.
ProjectType = Literal["sequence_analysis", "genome_assembly", "comparative"]
PROJECT_TYPES: tuple[ProjectType, ...] = (
    "sequence_analysis", "genome_assembly", "comparative")

ProjectStatus = Literal["active", "archived", "completed"]
PROJECT_STATUSES: tuple[ProjectStatus, ...] = ("active", "archived", "completed")

# Scalar brands.
ProjectName = NewType("ProjectName", NonEmptyString)          # <= 255 chars
ProjectDescription = NewType("ProjectDescription", str)       # any text, incl. empty


def parse_project_name(raw: str) -> ProjectName:
    """Creation point: non-empty name, max 255 chars."""
    value = parse_non_empty_string(raw)
    if len(value) > 255:
        raise ValueError("Project name cannot exceed 255 characters")
    return ProjectName(value)


def parse_project_description(raw: str) -> ProjectDescription:
    """Creation point: free-text description - no rule applies."""
    return ProjectDescription(raw)


def parse_project_type(raw: str) -> ProjectType:
    """Creation point: one of the closed ProjectType set."""
    lowered = raw.strip().lower()
    for member in PROJECT_TYPES:
        if lowered == member:
            return member
    raise ValueError(f"Project type must be one of: {list(PROJECT_TYPES)}")


def parse_project_status(raw: str) -> ProjectStatus:
    """Creation point: one of the closed ProjectStatus set."""
    lowered = raw.strip().lower()
    for member in PROJECT_STATUSES:
        if lowered == member:
            return member
    raise ValueError(f"Project status must be one of: {list(PROJECT_STATUSES)}")


__all__ = [
    "PROJECT_STATUSES",
    "PROJECT_TYPES",
    "EntityCount",
    "ProjectDescription",
    "ProjectName",
    "ProjectStatus",
    "ProjectType",
    "parse_project_description",
    "parse_project_name",
    "parse_project_status",
    "parse_project_type",
]
