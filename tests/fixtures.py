"""Domain-object factories for tests.

Pure constructors (no DB) so any lane can build valid entities quickly.
"""

from __future__ import annotations

from genestudio.domain.analysis_model import Analysis
from genestudio.domain.project_model import Project
from genestudio.domain.sequence_model_enhanced import Sequence


def make_project(name: str = "Test Project", project_id: int | None = None,
                 owner: int | None = None) -> Project:
    return Project(id=project_id, name=name, owner_account_id=owner)


def make_sequence(header: str = "seq1", sequence: str = "ATGC" * 25,
                  project_id: int = 1, seq_id: int | None = None,
                  seq_type: str = "dna", owner: int | None = None) -> Sequence:
    return Sequence(
        id=seq_id, project_id=project_id, header=header,
        sequence=sequence, sequence_type=seq_type, owner_account_id=owner,
    )


def make_analysis(analysis_type: str = "gc_content", project_id: int = 1,
                  sequence_id: int = 1, analysis_id: int | None = None,
                  status: str = "completed", owner: int | None = None,
                  results: dict | None = None) -> Analysis:
    return Analysis(
        id=analysis_id, project_id=project_id, sequence_id=sequence_id,
        analysis_type=analysis_type, status=status,
        results=results or {}, owner_account_id=owner,
    )
