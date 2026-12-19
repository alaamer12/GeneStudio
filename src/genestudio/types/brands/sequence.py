"""Tier 2 - sequence-domain brands.

Every meaning a sequence value carries: header, notes, tags, molecular
type, content, length, GC percentage. Closed sets are ``Literal`` unions
with a ``parse_*`` creation point (the literal is the default spelling;
see docs/architecture/language-architecture.md).

Policy: **reject** - inputs must already be correct; creation points
raise ``ValueError``. ``ValidatedSequence`` is the exception: its
alphabet check is delegated to ``validate_sequence_alphabet``, the single
owner of the IUPAC rules, which the domain model also calls at runtime
(dynamic callers bypass NewType brands).
"""

from __future__ import annotations

from typing import Literal, NewType

from genestudio.types.primitives import (
    NonEmptyString,
    NonNegativeIntNumber,
    Percentage,
    SequenceContent,
    parse_non_empty_string,
    parse_non_negative_int,
    parse_percentage,
)

# Closed set - molecular type of a sequence.
SequenceType = Literal["dna", "rna", "protein"]
SEQUENCE_TYPES: tuple[SequenceType, ...] = ("dna", "rna", "protein")

# Closed set - IUPAC alphabets accepted per molecular type. Single owner of
# the charset rule; ``parse_validated_sequence`` and the domain model's
# runtime ``validate()`` both delegate here. Mirrors the historical
# ``Sequence._validate_sequence_content`` contract exactly: comparison is
# case-insensitive (input is uppercased), ``-`` is NOT a valid character.
_SEQUENCE_ALPHABETS: dict[SequenceType, frozenset[str]] = {
    "dna": frozenset("ATCGN"),
    "rna": frozenset("AUCGN"),
    "protein": frozenset("ACDEFGHIKLMNPQRSTVWYX*"),
}

# Scalar brands over tier-1 refinements.
SequenceHeader = NewType("SequenceHeader", NonEmptyString)   # <= 500 chars
SequenceNotes = NewType("SequenceNotes", str)                # any text, incl. empty
SequenceTag = NewType("SequenceTag", NonEmptyString)
SequenceLength = NewType("SequenceLength", NonNegativeIntNumber)
GcPercentage = NewType("GcPercentage", Percentage)
ValidatedSequence = NewType("ValidatedSequence", SequenceContent)


def parse_sequence_header(raw: str) -> SequenceHeader:
    """Creation point: non-empty header, max 500 chars (reject policy)."""
    value = parse_non_empty_string(raw)
    if len(value) > 500:
        raise ValueError("Sequence header cannot exceed 500 characters")
    return SequenceHeader(value)


def parse_sequence_notes(raw: str) -> SequenceNotes:
    """Creation point: free-text notes - no rule applies (law: no rule is a decision)."""
    return SequenceNotes(raw)


def parse_sequence_tag(raw: str) -> SequenceTag:
    """Creation point: non-empty tag."""
    return SequenceTag(parse_non_empty_string(raw))


def parse_sequence_length(raw: int) -> SequenceLength:
    """Creation point: integer >= 0."""
    return SequenceLength(parse_non_negative_int(raw))


def parse_gc_percentage(raw: float) -> GcPercentage:
    """Creation point: finite percentage in [0.0, 100.0]."""
    return GcPercentage(parse_percentage(raw))


def parse_sequence_type(raw: str) -> SequenceType:
    """Creation point: one of the closed SequenceType set."""
    lowered = raw.strip().lower()
    for member in SEQUENCE_TYPES:
        if lowered == member:
            return member
    raise ValueError(f"Sequence type must be one of: {list(SEQUENCE_TYPES)}")


def validate_sequence_alphabet(sequence: str, seq_type: SequenceType) -> None:
    """Single owner of the IUPAC alphabet rule; raises ValueError on invalid chars.

    Empty content passes (absence is validated elsewhere); comparison is
    case-insensitive.
    """
    if not sequence:
        return
    alphabet = _SEQUENCE_ALPHABETS[seq_type]
    invalid = set(sequence.upper()) - alphabet
    if invalid:
        raise ValueError(
            f"Invalid {seq_type.upper()} characters: {invalid}"
        )


def parse_validated_sequence(raw: str, seq_type: SequenceType) -> ValidatedSequence:
    """Creation point: alphabet-checked sequence content."""
    validate_sequence_alphabet(raw, seq_type)
    return ValidatedSequence(SequenceContent(raw))


__all__ = [
    "SEQUENCE_TYPES",
    "GcPercentage",
    "SequenceHeader",
    "SequenceLength",
    "SequenceNotes",
    "SequenceTag",
    "SequenceType",
    "ValidatedSequence",
    "parse_gc_percentage",
    "parse_sequence_header",
    "parse_sequence_length",
    "parse_sequence_notes",
    "parse_sequence_tag",
    "parse_sequence_type",
    "parse_validated_sequence",
    "validate_sequence_alphabet",
]
