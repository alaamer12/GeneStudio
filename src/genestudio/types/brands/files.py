"""Tier 2 - file/export-domain brands.

Filesystem paths crossing the app boundary and the closed export/report
format sets. Policy: **reject**.
"""

from __future__ import annotations

from typing import Literal, NewType, cast

from genestudio.types.primitives import NonEmptyString, parse_non_empty_string

# A non-empty filesystem path as text (creation points in platform layer
# may additionally resolve it via pathlib).
FilePath = NewType("FilePath", NonEmptyString)

# Closed sets - mirror EXPORT_FORMATS / REPORT_FORMATS / EXPORT_KINDS in
# the services; the parse functions are the single validation owner.
ExportFormat = Literal["fasta", "csv", "json", "xlsx", "genbank"]
EXPORT_FORMATS: tuple[ExportFormat, ...] = (
    "fasta", "csv", "json", "xlsx", "genbank")

ReportFormat = Literal["html", "md", "pdf"]
REPORT_FORMATS: tuple[ReportFormat, ...] = ("html", "md", "pdf")

ExportKind = Literal["sequences", "analyses", "project"]
EXPORT_KINDS: tuple[ExportKind, ...] = ("sequences", "analyses", "project")


def parse_file_path(raw: str) -> FilePath:
    """Creation point: non-empty path text."""
    return FilePath(parse_non_empty_string(raw))


def _parse_member(raw: str, members: tuple[str, ...], kind: str) -> str:
    lowered = raw.strip().lower()
    for member in members:
        if lowered == member:
            return member
    raise ValueError(f"{kind} must be one of: {list(members)}")


def parse_export_format(raw: str) -> ExportFormat:
    """Creation point: one of the closed ExportFormat set."""
    # cast is legal here: this IS the creation point (tier law 4).
    return cast(ExportFormat, _parse_member(raw, EXPORT_FORMATS, "Export format"))


def parse_report_format(raw: str) -> ReportFormat:
    """Creation point: one of the closed ReportFormat set."""
    return cast(ReportFormat, _parse_member(raw, REPORT_FORMATS, "Report format"))


def parse_export_kind(raw: str) -> ExportKind:
    """Creation point: one of the closed ExportKind set."""
    return cast(ExportKind, _parse_member(raw, EXPORT_KINDS, "Export kind"))


__all__ = [
    "EXPORT_FORMATS",
    "EXPORT_KINDS",
    "REPORT_FORMATS",
    "ExportFormat",
    "ExportKind",
    "FilePath",
    "ReportFormat",
    "parse_export_format",
    "parse_export_kind",
    "parse_file_path",
    "parse_report_format",
]
