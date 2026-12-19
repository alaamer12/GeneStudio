"""Project data model with validation."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from genestudio.types.brands import (
    AccountId,
    EntityCount,
    ProjectDescription,
    ProjectId,
    ProjectName,
    ProjectStatus,
    ProjectType,
    make_account_id,
    make_project_id,
    parse_entity_count,
    parse_project_description,
    parse_project_name,
    parse_project_status,
    parse_project_type,
)
from genestudio.types.primitives import JsonObject

# Brand defaults - every default goes through its creation point.
_EMPTY_DESCRIPTION: ProjectDescription = parse_project_description("")
_ZERO_COUNT: EntityCount = parse_entity_count(0)


@dataclass
class Project:
    """Enhanced project model with validation."""

    id: ProjectId | None = None
    name: ProjectName = field(kw_only=True)  # required: projects are named
    type: ProjectType = "sequence_analysis"  # sequence_analysis, genome_assembly, comparative
    description: ProjectDescription = _EMPTY_DESCRIPTION
    created_date: datetime = field(default_factory=datetime.now)
    modified_date: datetime = field(default_factory=datetime.now)
    status: ProjectStatus = "active"  # active, archived, completed
    sequence_count: EntityCount = _ZERO_COUNT
    analysis_count: EntityCount = _ZERO_COUNT
    metadata: JsonObject = field(default_factory=dict)
    owner_account_id: AccountId | None = None

    def __post_init__(self) -> None:
        """Validate project data after initialization."""
        self.validate()

    def validate(self) -> None:
        """Validate project data - delegates to the brands' creation points
        (runtime guard for callers that bypass the static types)."""
        parse_project_name(self.name)
        parse_project_type(self.type)
        parse_project_status(self.status)
        parse_entity_count(self.sequence_count)
        parse_entity_count(self.analysis_count)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert project to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'description': self.description,
            'created_date': self.created_date.isoformat(),
            'modified_date': self.modified_date.isoformat(),
            'status': self.status,
            'sequence_count': self.sequence_count,
            'analysis_count': self.analysis_count,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'Project':
        """Create project from dictionary."""
        # Handle datetime conversion
        if isinstance(data.get('created_date'), str):
            data['created_date'] = datetime.fromisoformat(data['created_date'])
        if isinstance(data.get('modified_date'), str):
            data['modified_date'] = datetime.fromisoformat(data['modified_date'])
        
        # Handle metadata JSON string
        if isinstance(data.get('metadata'), str):
            data['metadata'] = json.loads(data['metadata'])

        # Boundary creation points: raw DB ints become branded ids.
        if data.get('id') is not None:
            data['id'] = make_project_id(int(data['id']))
        if data.get('owner_account_id') is not None:
            data['owner_account_id'] = make_account_id(int(data['owner_account_id']))

        # Boundary creation points for the remaining branded fields.
        if data.get('name') is not None:
            data['name'] = parse_project_name(str(data['name']))
        if data.get('type') is not None:
            data['type'] = parse_project_type(str(data['type']))
        if data.get('description') is not None:
            data['description'] = parse_project_description(str(data['description']))
        if data.get('status') is not None:
            data['status'] = parse_project_status(str(data['status']))
        if data.get('sequence_count') is not None:
            data['sequence_count'] = parse_entity_count(int(data['sequence_count']))
        if data.get('analysis_count') is not None:
            data['analysis_count'] = parse_entity_count(int(data['analysis_count']))

        return cls(**data)
    
    def update_modified_date(self) -> None:
        """Update the modified date to current time."""
        self.modified_date = datetime.now()
    
    def add_sequence(self) -> None:
        """Increment sequence count."""
        self.sequence_count = parse_entity_count(self.sequence_count + 1)
        self.update_modified_date()

    def remove_sequence(self) -> None:
        """Decrement sequence count."""
        if self.sequence_count > 0:
            self.sequence_count = parse_entity_count(self.sequence_count - 1)
            self.update_modified_date()

    def add_analysis(self) -> None:
        """Increment analysis count."""
        self.analysis_count = parse_entity_count(self.analysis_count + 1)
        self.update_modified_date()

    def remove_analysis(self) -> None:
        """Decrement analysis count."""
        if self.analysis_count > 0:
            self.analysis_count = parse_entity_count(self.analysis_count - 1)
            self.update_modified_date()