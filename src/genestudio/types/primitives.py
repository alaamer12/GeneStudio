"""Primitive raw-type owners.

These aliases/NewTypes name the unbranded shapes that flow through the system
before boundary validation upgrades them into ``brands``. Keep this module
stdlib-only and dependency-free.
"""

from __future__ import annotations

from typing import NewType

# Raw scalar owners - the ONLY place these raw meanings are named.
SequenceContent = NewType("SequenceContent", str)   # raw FASTA/sequence text
QualityScore = NewType("QualityScore", float)       # 0.0-1.0 unvalidated score
AccountName = NewType("AccountName", str)           # unvalidated account name

__all__ = [
    "AccountName",
    "QualityScore",
    "SequenceContent",
]
