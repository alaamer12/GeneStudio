"""Enhanced sequence data model with validation."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from genestudio.types.brands import (
    AccountId,
    FilePath,
    GcPercentage,
    ProjectId,
    SequenceHeader,
    SequenceId,
    SequenceLength,
    SequenceNotes,
    SequenceTag,
    SequenceType,
    ValidatedSequence,
    make_account_id,
    make_project_id,
    make_sequence_id,
    parse_file_path,
    parse_gc_percentage,
    parse_sequence_header,
    parse_sequence_length,
    parse_sequence_notes,
    parse_sequence_tag,
    parse_sequence_type,
    parse_validated_sequence,
    validate_sequence_alphabet,
)

# Brand defaults for optional fields - every default goes through its
# creation point (tier law: casts only at creation points).
_EMPTY_SEQUENCE: ValidatedSequence = parse_validated_sequence("", "dna")
_ZERO_LENGTH: SequenceLength = parse_sequence_length(0)
_ZERO_GC: GcPercentage = parse_gc_percentage(0.0)
_EMPTY_NOTES: SequenceNotes = parse_sequence_notes("")


@dataclass
class Sequence:
    """Enhanced sequence model with validation."""

    id: SequenceId | None = None
    project_id: ProjectId = field(kw_only=True)  # required: every sequence belongs to a project
    header: SequenceHeader = field(kw_only=True)  # required: sequences are named
    sequence: ValidatedSequence = _EMPTY_SEQUENCE
    sequence_type: SequenceType = "dna"  # dna, rna, protein
    length: SequenceLength = _ZERO_LENGTH
    gc_percentage: GcPercentage = _ZERO_GC
    notes: SequenceNotes = _EMPTY_NOTES
    tags: list[SequenceTag] = field(default_factory=list)
    created_date: datetime = field(default_factory=datetime.now)
    file_path: FilePath | None = None  # For large sequences stored as files
    owner_account_id: AccountId | None = None

    def __post_init__(self) -> None:
        """Validate and calculate sequence properties after initialization."""
        if self.sequence:
            self.length = parse_sequence_length(len(self.sequence))
            if self.sequence_type == "dna":
                self.gc_percentage = parse_gc_percentage(self._calculate_gc_percentage())
        self.validate()

    def validate(self) -> None:
        """Validate sequence data - delegates to the brands' creation points
        so the rule lives in exactly one place (runtime guard for callers
        that bypass the static types)."""
        parse_sequence_header(self.header)
        parse_sequence_type(self.sequence_type)

        if self.sequence:
            self._validate_sequence_content()

        make_project_id(self.project_id)  # raises if not positive

        parse_gc_percentage(self.gc_percentage)
    
    def _validate_sequence_content(self) -> None:
        """Validate sequence content - delegates to the single-owner
        alphabet rule in ``types.brands.sequence``."""
        validate_sequence_alphabet(self.sequence, self.sequence_type)
    
    def _calculate_gc_percentage(self) -> float:
        """Calculate GC percentage for DNA sequences."""
        if not self.sequence or self.sequence_type != "dna":
            return 0.0
        
        sequence_upper = self.sequence.upper()
        gc_count = sequence_upper.count('G') + sequence_upper.count('C')
        total_count = len([c for c in sequence_upper if c in 'ATCG'])
        
        if total_count == 0:
            return 0.0
        
        return round((gc_count / total_count) * 100, 2)
    
    def get_reverse_complement(self) -> str:
        """Get reverse complement for DNA sequences."""
        if self.sequence_type != "dna":
            raise ValueError("Reverse complement only available for DNA sequences")
        
        complement_map = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C', 'N': 'N'}
        complement = ''.join(complement_map.get(c.upper(), c) for c in self.sequence)
        return complement[::-1]
    
    def translate_to_protein(self, frame: int = 0) -> str:
        """Translate DNA/RNA sequence to protein."""
        if self.sequence_type not in ["dna", "rna"]:
            raise ValueError("Translation only available for DNA/RNA sequences")
        
        if frame < 0 or frame > 2:
            raise ValueError("Frame must be 0, 1, or 2")
        
        # Standard genetic code
        codon_table = {
            'TTT': 'F', 'TTC': 'F', 'TTA': 'L', 'TTG': 'L',
            'TCT': 'S', 'TCC': 'S', 'TCA': 'S', 'TCG': 'S',
            'TAT': 'Y', 'TAC': 'Y', 'TAA': '*', 'TAG': '*',
            'TGT': 'C', 'TGC': 'C', 'TGA': '*', 'TGG': 'W',
            'CTT': 'L', 'CTC': 'L', 'CTA': 'L', 'CTG': 'L',
            'CCT': 'P', 'CCC': 'P', 'CCA': 'P', 'CCG': 'P',
            'CAT': 'H', 'CAC': 'H', 'CAA': 'Q', 'CAG': 'Q',
            'CGT': 'R', 'CGC': 'R', 'CGA': 'R', 'CGG': 'R',
            'ATT': 'I', 'ATC': 'I', 'ATA': 'I', 'ATG': 'M',
            'ACT': 'T', 'ACC': 'T', 'ACA': 'T', 'ACG': 'T',
            'AAT': 'N', 'AAC': 'N', 'AAA': 'K', 'AAG': 'K',
            'AGT': 'S', 'AGC': 'S', 'AGA': 'R', 'AGG': 'R',
            'GTT': 'V', 'GTC': 'V', 'GTA': 'V', 'GTG': 'V',
            'GCT': 'A', 'GCC': 'A', 'GCA': 'A', 'GCG': 'A',
            'GAT': 'D', 'GAC': 'D', 'GAA': 'E', 'GAG': 'E',
            'GGT': 'G', 'GGC': 'G', 'GGA': 'G', 'GGG': 'G'
        }
        
        # Convert RNA to DNA for codon table lookup
        sequence = self.sequence.upper().replace('U', 'T')
        
        # Extract sequence starting from frame
        sequence = sequence[frame:]
        
        # Translate codons
        protein = []
        for i in range(0, len(sequence) - 2, 3):
            codon = sequence[i:i+3]
            if len(codon) == 3:
                amino_acid = codon_table.get(codon, 'X')
                protein.append(amino_acid)
        
        return ''.join(protein)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert sequence to dictionary."""
        return {
            'id': self.id,
            'project_id': self.project_id,
            'header': self.header,
            'sequence': self.sequence,
            'sequence_type': self.sequence_type,
            'length': self.length,
            'gc_percentage': self.gc_percentage,
            'notes': self.notes,
            'tags': ','.join(self.tags) if self.tags else '',
            'created_date': self.created_date.isoformat(),
            'file_path': self.file_path
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'Sequence':
        """Create sequence from dictionary."""
        # Handle datetime conversion
        if isinstance(data.get('created_date'), str):
            data['created_date'] = datetime.fromisoformat(data['created_date'])
        
        # Handle tags conversion
        if isinstance(data.get('tags'), str):
            data['tags'] = [tag.strip() for tag in data['tags'].split(',') if tag.strip()]

        # Boundary creation points: raw DB ints become branded ids.
        if data.get('id') is not None:
            data['id'] = make_sequence_id(int(data['id']))
        if data.get('project_id') is not None:
            data['project_id'] = make_project_id(int(data['project_id']))
        if data.get('owner_account_id') is not None:
            data['owner_account_id'] = make_account_id(int(data['owner_account_id']))

        # Boundary creation points for the remaining branded fields.
        # Order matters: sequence_type must be parsed before sequence.
        if data.get('header') is not None:
            data['header'] = parse_sequence_header(str(data['header']))
        if data.get('sequence_type') is not None:
            data['sequence_type'] = parse_sequence_type(str(data['sequence_type']))
        if data.get('sequence') is not None:
            data['sequence'] = parse_validated_sequence(
                str(data['sequence']), data.get('sequence_type') or 'dna')
        if data.get('length') is not None:
            data['length'] = parse_sequence_length(int(data['length']))
        if data.get('gc_percentage') is not None:
            data['gc_percentage'] = parse_gc_percentage(float(data['gc_percentage']))
        if data.get('notes') is not None:
            data['notes'] = parse_sequence_notes(str(data['notes']))
        if isinstance(data.get('tags'), list):
            data['tags'] = [parse_sequence_tag(str(t)) for t in data['tags']]
        if data.get('file_path'):
            data['file_path'] = parse_file_path(str(data['file_path']))

        return cls(**data)
    
    def add_tag(self, tag: str) -> None:
        """Add a tag to the sequence."""
        tag = tag.strip()
        if tag and tag not in self.tags:
            self.tags.append(parse_sequence_tag(tag))

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the sequence."""
        self.tags = [t for t in self.tags if t != tag]
    
    def has_tag(self, tag: str) -> bool:
        """Check if sequence has a specific tag."""
        return tag in self.tags