"""Analysis data model with validation."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from genestudio.types.brands import (
    AccountId,
    AnalysisId,
    AnalysisStatus,
    AnalysisType,
    ErrorMessage,
    ExecutionSeconds,
    ProjectId,
    SequenceId,
    make_account_id,
    make_analysis_id,
    make_project_id,
    make_sequence_id,
    parse_analysis_status,
    parse_analysis_type,
    parse_error_message,
    parse_execution_seconds,
)
from genestudio.types.primitives import JsonObject

_ZERO_SECONDS: ExecutionSeconds = parse_execution_seconds(0.0)


@dataclass
class Analysis:
    """Analysis model with validation."""

    id: AnalysisId | None = None
    project_id: ProjectId = field(kw_only=True)   # required: analyses are project-scoped
    sequence_id: SequenceId = field(kw_only=True)  # required: analyses run on a sequence
    analysis_type: AnalysisType = field(kw_only=True)  # required: what was run
    parameters: JsonObject = field(default_factory=dict)
    results: JsonObject = field(default_factory=dict)
    status: AnalysisStatus = "pending"  # pending, running, completed, failed
    error_message: ErrorMessage | None = None
    execution_time: ExecutionSeconds = _ZERO_SECONDS
    created_date: datetime = field(default_factory=datetime.now)
    owner_account_id: AccountId | None = None

    def __post_init__(self) -> None:
        """Validate analysis data after initialization."""
        self.validate()

    def validate(self) -> None:
        """Validate analysis data - delegates to the brands' creation points
        (runtime guard for callers that bypass the static types)."""
        parse_analysis_type(self.analysis_type)
        parse_analysis_status(self.status)
        make_project_id(self.project_id)    # raises if not positive
        make_sequence_id(self.sequence_id)  # raises if not positive
        parse_execution_seconds(self.execution_time)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert analysis to dictionary."""
        return {
            'id': self.id,
            'project_id': self.project_id,
            'sequence_id': self.sequence_id,
            'analysis_type': self.analysis_type,
            'parameters': json.dumps(self.parameters),
            'results': json.dumps(self.results),
            'status': self.status,
            'error_message': self.error_message,
            'execution_time': self.execution_time,
            'created_date': self.created_date.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'Analysis':
        """Create analysis from dictionary."""
        # Handle datetime conversion
        if isinstance(data.get('created_date'), str):
            data['created_date'] = datetime.fromisoformat(data['created_date'])
        
        # Handle JSON string conversion
        if isinstance(data.get('parameters'), str):
            data['parameters'] = json.loads(data['parameters'])
        if isinstance(data.get('results'), str):
            data['results'] = json.loads(data['results'])

        # Boundary creation points: raw DB ints become branded ids.
        if data.get('id') is not None:
            data['id'] = make_analysis_id(int(data['id']))
        if data.get('project_id') is not None:
            data['project_id'] = make_project_id(int(data['project_id']))
        if data.get('sequence_id') is not None:
            data['sequence_id'] = make_sequence_id(int(data['sequence_id']))
        if data.get('owner_account_id') is not None:
            data['owner_account_id'] = make_account_id(int(data['owner_account_id']))

        # Boundary creation points for the remaining branded fields.
        if data.get('analysis_type') is not None:
            data['analysis_type'] = parse_analysis_type(str(data['analysis_type']))
        if data.get('status') is not None:
            data['status'] = parse_analysis_status(str(data['status']))
        if data.get('error_message'):
            data['error_message'] = parse_error_message(str(data['error_message']))
        if data.get('execution_time') is not None:
            data['execution_time'] = parse_execution_seconds(float(data['execution_time']))

        return cls(**data)
    
    def start_execution(self) -> None:
        """Mark analysis as running."""
        self.status = "running"
        self.error_message = None
    
    def complete_execution(self, results: JsonObject, execution_time: float) -> None:
        """Mark analysis as completed with results."""
        self.status = "completed"
        self.results = results
        self.execution_time = parse_execution_seconds(execution_time)
        self.error_message = None

    def fail_execution(self, error_message: str, execution_time: float = 0.0) -> None:
        """Mark analysis as failed with error message."""
        self.status = "failed"
        self.error_message = parse_error_message(error_message)
        self.execution_time = parse_execution_seconds(execution_time)
        self.results = {}
    
    def is_completed(self) -> bool:
        """Check if analysis is completed."""
        return self.status == "completed"
    
    def is_failed(self) -> bool:
        """Check if analysis failed."""
        return self.status == "failed"
    
    def is_running(self) -> bool:
        """Check if analysis is running."""
        return self.status == "running"