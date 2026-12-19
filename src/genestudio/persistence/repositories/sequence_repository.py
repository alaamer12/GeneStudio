"""Sequence repository with CRUD operations and metadata handling."""

import builtins
from pathlib import Path
from typing import Any

from genestudio.domain.sequence_model_enhanced import Sequence
from genestudio.persistence.repositories.base_repository import BaseRepository, RepositoryError
from genestudio.types.brands import (
    AccountId,
    ProjectId,
    SequenceId,
    make_sequence_id,
    parse_file_path,
    parse_validated_sequence,
)


class SequenceRepository(BaseRepository[Sequence, SequenceId]):
    """Repository for sequence data access operations."""
    
    def __init__(self, account_id: AccountId | None = None) -> None:
        """Initialize sequence repository scoped to ``account_id``."""
        super().__init__(account_id)
        self.data_dir = Path("data/sequences")
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def create(self, sequence: Sequence) -> Sequence:
        """Create a new sequence."""
        try:
            # Prepare data for insertion
            data = sequence.to_dict()
            data.pop('id', None)  # Remove ID for auto-generation
            
            # Get next ID
            conn = self.db_manager.get_connection()
            result = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM sequences").fetchall()
            next_id = result[0][0]
            
            # Insert sequence metadata
            query = """
                INSERT INTO sequences (id, project_id, header, sequence, sequence_type, 
                                     length, gc_percentage, notes, tags, file_path, created_date,
                                     owner_account_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                next_id, data['project_id'], data['header'], data['sequence'],
                data['sequence_type'], data['length'], data['gc_percentage'],
                data['notes'], data['tags'], data['file_path'], data['created_date'],
                self.account_id
            )
            
            conn.execute(query, params)
            sequence.id = make_sequence_id(next_id)
            
            # For large sequences, store in file and update file_path
            if len(sequence.sequence) > 10000:  # Store sequences > 10KB in files
                file_path = self._store_sequence_file(sequence)
                sequence.file_path = parse_file_path(str(file_path))
                
                # Update file path in database and clear sequence data
                scope_sql0, scope_params0 = self._scope_and()
                update_query = "UPDATE sequences SET file_path = ?, sequence = '' WHERE id = ?" + scope_sql0
                self._execute_query(update_query, (str(file_path), sequence.id, *scope_params0))
            
            # Log activity
            self._log_activity("create", "sequence", sequence.id,
                             f"Created sequence '{sequence.header}' in project {sequence.project_id}")

            return sequence

        except Exception as e:
            self.logger.error(f"Failed to create sequence: {e}")
            raise RepositoryError(f"Failed to create sequence: {e}") from e

    def create_many(self, sequences: builtins.list[Sequence]) -> builtins.list[Sequence]:
        """Batch-create sequences with one id allocation and one transaction.

        Used by bulk imports: per-row ``create`` costs three DB round-trips
        per sequence (id lookup, insert, activity log), which dominates
        large-file import time. Large sequences (>10KB) still get file
        storage and a follow-up UPDATE, exactly as ``create`` does.
        """
        if not sequences:
            return []
        try:
            conn = self.db_manager.get_connection()
            result = conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM sequences"
            ).fetchall()
            next_id = int(result[0][0])

            insert_query = """
                INSERT INTO sequences (id, project_id, header, sequence, sequence_type,
                                     length, gc_percentage, notes, tags, file_path, created_date,
                                     owner_account_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params_list = []
            for offset, sequence in enumerate(sequences):
                data = sequence.to_dict()
                data.pop('id', None)
                new_id = next_id + offset
                sequence.id = make_sequence_id(new_id)
                params_list.append((
                    new_id, data['project_id'], data['header'], data['sequence'],
                    data['sequence_type'], data['length'], data['gc_percentage'],
                    data['notes'], data['tags'], data['file_path'], data['created_date'],
                    self.account_id
                ))

            def _insert_all(c: Any) -> None:
                c.executemany(insert_query, params_list)

            self.db_manager.execute_transaction([_insert_all])

            for sequence in sequences:
                if len(sequence.sequence) > 10000:
                    file_path = self._store_sequence_file(sequence)
                    sequence.file_path = parse_file_path(str(file_path))
                    scope_sql0, scope_params0 = self._scope_and()
                    update_query = ("UPDATE sequences SET file_path = ?, sequence = '' WHERE id = ?"
                                    + scope_sql0)
                    self._execute_query(update_query,
                                        (str(file_path), sequence.id, *scope_params0))

            self._log_activity(
                "create", "sequence", next_id,
                f"Bulk created {len(sequences)} sequences"
            )
            return sequences

        except Exception as e:
            self.logger.error(f"Failed to batch-create sequences: {e}")
            raise RepositoryError(f"Failed to batch-create sequences: {e}") from e

    def get_headers_by_project(self, project_id: ProjectId) -> set[str]:
        """Return existing sequence headers for a project (duplicate checks)."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = "SELECT header FROM sequences WHERE project_id = ?" + scope_sql
            rows = self._execute_query(query, (project_id, *scope_params))
            return {str(row["header"]) for row in rows}
        except Exception as e:
            self.logger.error(f"Failed to get sequence headers: {e}")
            raise RepositoryError(f"Failed to get sequence headers: {e}") from e

    def get_by_id(self, sequence_id: SequenceId) -> Sequence | None:
        """Get sequence by ID."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = "SELECT * FROM sequences WHERE id = ?" + scope_sql
            result = self._execute_query(query, (sequence_id, *scope_params))
            
            if not result:
                return None
            
            sequence = Sequence.from_dict(result[0])
            
            # Load sequence from file if stored externally
            if sequence.file_path and not sequence.sequence:
                sequence.sequence = parse_validated_sequence(
                    self._load_sequence_file(sequence.file_path),
                    sequence.sequence_type)
                # Recalculate properties
                sequence.__post_init__()
            
            return sequence
            
        except Exception as e:
            self.logger.error(f"Failed to get sequence {sequence_id}: {e}")
            raise RepositoryError(f"Failed to get sequence: {e}") from e
    
    def update(self, sequence: Sequence) -> bool:
        """Update an existing sequence."""
        try:
            if not sequence.id:
                raise RepositoryError("Sequence ID is required for update")
            
            # Prepare data for update
            data = sequence.to_dict()
            
            # Handle large sequence storage
            if len(sequence.sequence) > 10000:
                file_path = self._store_sequence_file(sequence)
                sequence.file_path = parse_file_path(str(file_path))
                data['file_path'] = str(file_path)
                data['sequence'] = ''  # Clear sequence data from database
            
            scope_sql, scope_params = self._scope_and()
            query = """
                UPDATE sequences 
                SET project_id = ?, header = ?, sequence = ?, sequence_type = ?,
                    length = ?, gc_percentage = ?, notes = ?, tags = ?, file_path = ?
                WHERE id = ?
            """ + scope_sql
            
            params = (data['project_id'], data['header'], data['sequence'], data['sequence_type'], data['length'], data['gc_percentage'], data['notes'], data['tags'], data['file_path'], sequence.id, *scope_params)
            
            self._execute_query(query, params)
            
            # Log activity
            self._log_activity("update", "sequence", sequence.id, 
                             f"Updated sequence '{sequence.header}'")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update sequence {sequence.id}: {e}")
            raise RepositoryError(f"Failed to update sequence: {e}") from e
    
    def delete(self, sequence_id: SequenceId) -> bool:
        """Delete a sequence and associated files."""
        try:
            # Get sequence info for cleanup
            sequence = self.get_by_id(sequence_id)
            if not sequence:
                return False
            
            # Delete associated analyses first
            analyses_query = "DELETE FROM analyses WHERE sequence_id = ?"
            self._execute_query(analyses_query, (sequence_id,))
            
            # Delete sequence file if exists
            if sequence.file_path:
                self._delete_sequence_file(sequence.file_path)
            
            # Delete sequence record
            scope_sql, scope_params = self._scope_and()
            query = "DELETE FROM sequences WHERE id = ?" + scope_sql
            self._execute_query(query, (sequence_id, *scope_params))
            
            # Log activity
            self._log_activity("delete", "sequence", sequence_id, 
                             f"Deleted sequence '{sequence.header}'")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete sequence {sequence_id}: {e}")
            raise RepositoryError(f"Failed to delete sequence: {e}") from e
    
    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[Sequence]:
        """List sequences with optional filters."""
        try:
            base_query = "SELECT * FROM sequences"
            filters = dict(filters or {})
            limit = filters.pop('limit', None)
            where_clause, params = self._build_where_clause(filters)
            where_clause, params = self._merge_scope(where_clause, params)
            order_clause = self._build_order_clause("created_date", order_desc=True)

            query = base_query + where_clause + order_clause
            if limit is not None:
                query += " LIMIT ?"
                params = (*params, limit)
            result = self._execute_query(query, params)
            
            sequences = []
            for row in result:
                sequence = Sequence.from_dict(row)
                
                # Load sequence from file if needed (for small sequences only in list view)
                if sequence.file_path and not sequence.sequence and sequence.length <= 1000:
                    try:
                        sequence.sequence = parse_validated_sequence(
                            self._load_sequence_file(sequence.file_path),
                            sequence.sequence_type)
                        sequence.__post_init__()
                    except Exception as e:
                        self.logger.warning(f"Failed to load sequence file {sequence.file_path}: {e}")
                
                sequences.append(sequence)
            
            return sequences
            
        except Exception as e:
            self.logger.error(f"Failed to list sequences: {e}")
            raise RepositoryError(f"Failed to list sequences: {e}") from e
    
    def get_by_project(self, project_id: ProjectId) -> builtins.list[Sequence]:
        """Get all sequences for a project."""
        return self.list({"project_id": project_id})
    
    def get_by_type(self, sequence_type: str) -> builtins.list[Sequence]:
        """Get sequences by type (dna, rna, protein)."""
        return self.list({"sequence_type": sequence_type})
    
    def get_by_header(self, header: str, project_id: ProjectId | None = None) -> Sequence | None:
        """Get sequence by header within a project."""
        try:
            base_query = "SELECT * FROM sequences WHERE header = ?"
            params: builtins.list[Any] = [header]
            
            if project_id:
                base_query += " AND project_id = ?"
                params.append(project_id)
            
            scope_sql, scope_params = self._scope_and()
            base_query += scope_sql
            params.extend(scope_params)
            
            base_query += " LIMIT 1"
            
            result = self._execute_query(base_query, tuple(params))
            
            if not result:
                return None
            
            sequence = Sequence.from_dict(result[0])
            
            # Load sequence from file if stored externally
            if sequence.file_path and not sequence.sequence:
                sequence.sequence = parse_validated_sequence(
                    self._load_sequence_file(sequence.file_path),
                    sequence.sequence_type)
                sequence.__post_init__()
            
            return sequence
            
        except Exception as e:
            self.logger.error(f"Failed to get sequence by header: {e}")
            raise RepositoryError(f"Failed to get sequence by header: {e}") from e
    
    def search_sequences(self, search_term: str, project_id: ProjectId | None = None) -> builtins.list[Sequence]:
        """Search sequences by header or notes."""
        try:
            base_query = """
                SELECT * FROM sequences 
                WHERE (header ILIKE ? OR notes ILIKE ?)
            """
            
            params: builtins.list[Any] = [f"%{search_term}%", f"%{search_term}%"]
            
            if project_id:
                base_query += " AND project_id = ?"
                params.append(project_id)
            
            scope_sql, scope_params = self._scope_and()
            base_query += scope_sql
            params.extend(scope_params)
            
            base_query += " ORDER BY created_date DESC"
            
            result = self._execute_query(base_query, tuple(params))
            
            return [Sequence.from_dict(row) for row in result]
            
        except Exception as e:
            self.logger.error(f"Failed to search sequences: {e}")
            raise RepositoryError(f"Failed to search sequences: {e}") from e
    
    def get_sequence_statistics(self, project_id: ProjectId | None = None) -> dict[str, Any]:
        """Get sequence statistics."""
        try:
            base_query = """
                SELECT 
                    COUNT(*) as total_sequences,
                    COUNT(CASE WHEN sequence_type = 'dna' THEN 1 END) as dna_sequences,
                    COUNT(CASE WHEN sequence_type = 'rna' THEN 1 END) as rna_sequences,
                    COUNT(CASE WHEN sequence_type = 'protein' THEN 1 END) as protein_sequences,
                    AVG(length) as avg_length,
                    MAX(length) as max_length,
                    MIN(length) as min_length,
                    AVG(gc_percentage) as avg_gc_percentage
                FROM sequences
            """
            
            params: builtins.list[Any] = []
            where_parts = []
            if project_id:
                where_parts.append("project_id = ?")
                params.append(project_id)
            frag, scope_params = self._account_scope()
            if frag:
                where_parts.append(frag)
                params.extend(scope_params)
            if where_parts:
                base_query += " WHERE " + " AND ".join(where_parts)
            
            result = self._execute_query(base_query, tuple(params))
            if not result:
                return {}
            
            stats = result[0]
            
            # Convert None values to 0
            for key, value in stats.items():
                if value is None:
                    stats[key] = 0
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get sequence statistics: {e}")
            raise RepositoryError(f"Failed to get sequence statistics: {e}") from e
    
    def get_sequences_by_tag(self, tag: str, project_id: ProjectId | None = None) -> builtins.list[Sequence]:
        """Get sequences by tag."""
        try:
            base_query = "SELECT * FROM sequences WHERE tags LIKE ?"
            params: builtins.list[Any] = [f"%{tag}%"]
            
            if project_id:
                base_query += " AND project_id = ?"
                params.append(project_id)
            
            scope_sql, scope_params = self._scope_and()
            base_query += scope_sql
            params.extend(scope_params)
            
            base_query += " ORDER BY created_date DESC"
            
            result = self._execute_query(base_query, tuple(params))
            
            # Filter results to ensure exact tag match
            sequences = []
            for row in result:
                sequence = Sequence.from_dict(row)
                if sequence.has_tag(tag):
                    sequences.append(sequence)
            
            return sequences
            
        except Exception as e:
            self.logger.error(f"Failed to get sequences by tag: {e}")
            raise RepositoryError(f"Failed to get sequences by tag: {e}") from e
    
    def _store_sequence_file(self, sequence: Sequence) -> Path:
        """Store sequence data in a file."""
        try:
            file_path = self.data_dir / f"seq_{sequence.id}.fasta"
            
            with open(file_path, 'w') as f:
                f.write(f">{sequence.header}\n")
                # Write sequence in 80-character lines
                seq = sequence.sequence
                for i in range(0, len(seq), 80):
                    f.write(seq[i:i+80] + '\n')
            
            return file_path
            
        except Exception as e:
            self.logger.error(f"Failed to store sequence file: {e}")
            raise RepositoryError(f"Failed to store sequence file: {e}") from e
    
    def _load_sequence_file(self, file_path: str) -> str:
        """Load sequence data from a file."""
        try:
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"Sequence file not found: {file_path}")
            
            sequence_lines = []
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('>'):
                        sequence_lines.append(line)
            
            return ''.join(sequence_lines)
            
        except Exception as e:
            self.logger.error(f"Failed to load sequence file {file_path}: {e}")
            raise RepositoryError(f"Failed to load sequence file: {e}") from e
    
    def _delete_sequence_file(self, file_path: str) -> None:
        """Delete sequence file."""
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                self.logger.info(f"Deleted sequence file: {file_path}")
        except Exception as e:
            self.logger.warning(f"Failed to delete sequence file {file_path}: {e}")
    
    def _log_activity(self, action: str, entity_type: str, entity_id: int, description: str) -> None:
        """Log activity for audit trail."""
        try:
            # Get next ID for activity log
            conn = self.db_manager.get_connection()
            result = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM activity_log").fetchall()
            next_id = result[0][0]
            
            query = """
                INSERT INTO activity_log (id, action, entity_type, entity_id, description, owner_account_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            
            params = (next_id, action, entity_type, entity_id, description, self.account_id)
            conn.execute(query, params)
            
        except Exception as e:
            self.logger.warning(f"Failed to log activity: {e}")