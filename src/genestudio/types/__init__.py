"""Typing tiers for GeneStudio (see docs/architecture/language-architecture.md).

Three tiers, one-way dependencies:

- ``primitives`` - raw-type owners (aliases/NewTypes for unbranded values)
- ``brands``     - nominal wrappers; exactly one creation/validation point each
- ``shapes``     - frozen records / tagged unions built on primitives+brands

``domain`` consumes these; nothing here imports from ``domain``, ``services``,
``persistence``, or ``ui``.

This ``__init__`` is the public surface: consumers import brands and
creation points from ``genestudio.types`` directly; the submodules are the
implementation.
"""

from genestudio.types.brands import (
    AccountId,
    AnalysisId,
    ProjectId,
    SequenceId,
    ValidatedSequence,
    make_account_id,
    make_analysis_id,
    make_project_id,
    make_sequence_id,
    parse_account_name,
)
from genestudio.types.primitives import (
    AccountName,
    JsonObject,
    QualityScore,
    SequenceContent,
)
from genestudio.types.shapes import AccountShape, SequenceShape

__all__ = [
    "AccountId",
    "AccountName",
    "AccountShape",
    "AnalysisId",
    "JsonObject",
    "ProjectId",
    "QualityScore",
    "SequenceContent",
    "SequenceId",
    "SequenceShape",
    "ValidatedSequence",
    "make_account_id",
    "make_analysis_id",
    "make_project_id",
    "make_sequence_id",
    "parse_account_name",
]
