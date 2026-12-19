"""Tier 1 - string primitive family.

The only file that names ``str`` refinements for text. Owns the generic
visible states: emptiness. Domain meanings (headers, names, queries) live
in ``genestudio.types.brands`` built on these refinements.

Policy: **reject** - runtime values must already satisfy the refinement;
creation points raise ``ValueError`` on violation. Normalization (trim,
case) is a caller's explicit step, never hidden inside a creation point.
"""

from __future__ import annotations

from typing import NewType

# The plain type - a deliberate "any string is fine" marker. Used as a
# chain base and as creation-point/boundary input, never where emptiness
# or content rules matter.
PlainString = str

# Visible-state refinements (distinguishable by looking at one value).
NonEmptyString = NewType("NonEmptyString", PlainString)
SequenceContent = NewType("SequenceContent", PlainString)  # raw FASTA/sequence text


def parse_non_empty_string(raw: str) -> NonEmptyString:
    """Creation point: reject empty or whitespace-only text."""
    if not raw or not raw.strip():
        raise ValueError("string must be non-empty")
    return NonEmptyString(raw)


__all__ = [
    "NonEmptyString",
    "PlainString",
    "SequenceContent",
    "parse_non_empty_string",
]
