"""Project repository with CRUD operations and project lifecycle management."""

import builtins
import json
from datetime import datetime
from typing import Any

from genestudio.domain.project_model import Project
from genestudio.persistence.repositories.base_repository import BaseRepository, RepositoryError
from genestudio.types.brands import ProjectId, make_project_id


class ProjectRepository(BaseRepository[Project, ProjectId]):
    """Repository for project data access operations."""
    
    def create(self, project: Project) -> Project:
        """Create a new project."""
        try:
            # Prepare data for insertion
            data = project.to_dict()
            data.pop('id', None)  # Remove ID for auto-generation
            
            # Convert datetime objects to strings
            data['created_date'] = project.created_date.isoformat()
            data['modified_date'] = project.modified_date.isoformat()
            data['metadata'] = json.dumps(project.metadata)
            
            # Get next ID
            conn = self.db_manager.get_connection()
            result = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 as next_id FROM projects").fetchall()
            next_id = result[0][0]
            
            # Insert project
            query = """
                INSERT INTO projects (id, name, type, description, created_date, modified_date, 
                                    status, sequence_count, analysis_count, metadata, owner_account_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            params = (
                next_id, data['name'], data['type'], data['description'],
                data['created_date'], data['modified_date'], data['status'],
                data['sequence_count'], data['analysis_count'], data['metadata'],
                self.account_id
            )
            
            conn.execute(query, params)
            project.id = make_project_id(next_id)
            
            # Log activity
            self._log_activity("create", "project", project.id, f"Created project '{project.name}'")
            
            return project
            
        except Exception as e:
            self.logger.error(f"Failed to create project: {e}")
            raise RepositoryError(f"Failed to create project: {e}") from e
    
    def get_by_id(self, project_id: ProjectId) -> Project | None:
        """Get project by ID."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = "SELECT * FROM projects WHERE id = ?" + scope_sql
            result = self._execute_query(query, (project_id, *scope_params))
            
            if not result:
                return None
            
            return Project.from_dict(result[0])
            
        except Exception as e:
            self.logger.error(f"Failed to get project {project_id}: {e}")
            raise RepositoryError(f"Failed to get project: {e}") from e
    
    def update(self, project: Project) -> bool:
        """Update an existing project."""
        try:
            if not project.id:
                raise RepositoryError("Project ID is required for update")
            
            # Update modified date
            project.update_modified_date()
            
            # Prepare data for update
            data = project.to_dict()
            
            scope_sql, scope_params = self._scope_and()
            query = """
                UPDATE projects 
                SET name = ?, type = ?, description = ?, modified_date = ?, 
                    status = ?, sequence_count = ?, analysis_count = ?, metadata = ?
                WHERE id = ?
            """ + scope_sql
            
            params = (data['name'], data['type'], data['description'], data['modified_date'], data['status'], data['sequence_count'], data['analysis_count'], json.dumps(project.metadata), project.id, *scope_params)
            
            self._execute_query(query, params)
            
            # Log activity
            self._log_activity("update", "project", project.id, f"Updated project '{project.name}'")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update project {project.id}: {e}")
            raise RepositoryError(f"Failed to update project: {e}") from e
    
    def delete(self, project_id: ProjectId) -> bool:
        """Delete a project and all associated data."""
        try:
            # Get project name for logging (scoped: foreign ids are invisible)
            project = self.get_by_id(project_id)
            if project is None:
                return False
            project_name = project.name
            
            # Delete in transaction (cascading deletes handled by foreign keys)
            def delete_operations(conn: Any) -> None:
                # Delete analyses first
                conn.execute("DELETE FROM analyses WHERE project_id = ?", (project_id,))
                # Delete sequences
                conn.execute("DELETE FROM sequences WHERE project_id = ?", (project_id,))
                # Delete project
                conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            
            self._execute_transaction([delete_operations])
            
            # Log activity
            self._log_activity("delete", "project", project_id, f"Deleted project '{project_name}'")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete project {project_id}: {e}")
            raise RepositoryError(f"Failed to delete project: {e}") from e
    
    def list(self, filters: dict[str, Any] | None = None) -> builtins.list[Project]:
        """List projects with optional filters."""
        try:
            base_query = "SELECT * FROM projects"
            filters = dict(filters or {})
            limit = filters.pop('limit', None)
            
            # Separate ordering parameters from WHERE filters
            order_by = None
            order_desc = True
            where_filters = {}
            
            if filters:
                # Extract ordering parameters
                order_by = filters.get('order_by', 'modified_date')
                order_direction = filters.get('order', 'desc')
                order_desc = order_direction.lower() == 'desc'
                
                # Build WHERE filters (exclude ordering parameters)
                where_filters = {k: v for k, v in filters.items() 
                               if k not in ['order_by', 'order', 'search']}
                
                # Handle search parameter specially
                if 'search' in filters:
                    # Search will be handled in a custom WHERE clause
                    pass
            else:
                order_by = 'modified_date'
            
            # Build WHERE clause
            where_clause, params = self._build_where_clause(where_filters)
            
            # Handle search separately if present
            if filters and 'search' in filters:
                search_term = filters['search']
                if search_term:
                    search_clause = " (name ILIKE ? OR description ILIKE ?)"
                    search_params = (f"%{search_term}%", f"%{search_term}%")
                    
                    if where_clause:
                        where_clause += " AND" + search_clause
                        params = params + search_params
                    else:
                        where_clause = " WHERE" + search_clause
                        params = search_params
            
            # Account scope is always applied last so it ANDs with any filters
            where_clause, params = self._merge_scope(where_clause, params)

            # Build ORDER BY clause
            order_clause = self._build_order_clause(order_by, order_desc)

            query = base_query + where_clause + order_clause
            if limit is not None:
                query += " LIMIT ?"
                params = (*params, limit)
            result = self._execute_query(query, params)
            
            return [Project.from_dict(row) for row in result]
            
        except Exception as e:
            self.logger.error(f"Failed to list projects: {e}")
            raise RepositoryError(f"Failed to list projects: {e}") from e
    
    def get_by_name(self, name: str) -> Project | None:
        """Get project by name."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = "SELECT * FROM projects WHERE name = ?" + scope_sql
            result = self._execute_query(query, (name, *scope_params))
            
            if not result:
                return None
            
            return Project.from_dict(result[0])
            
        except Exception as e:
            self.logger.error(f"Failed to get project by name '{name}': {e}")
            raise RepositoryError(f"Failed to get project by name: {e}") from e
    
    def get_active_projects(self) -> builtins.list[Project]:
        """Get all active projects."""
        return self.list({"status": "active"})
    
    def get_project_statistics(self) -> dict[str, Any]:
        """Get project statistics for dashboard."""
        try:
            stats_query = """
                SELECT 
                    COUNT(*) as total_projects,
                    COUNT(CASE WHEN status = 'active' THEN 1 END) as active_projects,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_projects,
                    COUNT(CASE WHEN status = 'archived' THEN 1 END) as archived_projects,
                    SUM(sequence_count) as total_sequences,
                    SUM(analysis_count) as total_analyses
                FROM projects
            """
            scope_sql, scope_params = self._scope_and()
            stats_query += " WHERE 1=1" + scope_sql if scope_sql else ""
            result = self._execute_query(stats_query, scope_params)
            if not result:
                return {}
            
            stats = result[0]
            
            # Get recent activity
            recent_query = """
                SELECT COUNT(*) as recent_projects
                FROM projects 
                WHERE created_date >= (CURRENT_TIMESTAMP - INTERVAL 7 DAY)
            """
            rscope_sql, rscope_params = self._scope_and()
            recent_query += " AND 1=1" + rscope_sql if rscope_sql else ""
            recent_result = self._execute_query(recent_query, rscope_params)
            if recent_result:
                stats['recent_projects'] = recent_result[0]['recent_projects']
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get project statistics: {e}")
            raise RepositoryError(f"Failed to get project statistics: {e}") from e
    
    def update_sequence_count(self, project_id: ProjectId, delta: int) -> bool:
        """Update sequence count for a project."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = """
                UPDATE projects 
                SET sequence_count = sequence_count + ?, modified_date = ?
                WHERE id = ?
            """ + scope_sql
            
            params = (delta, datetime.now().isoformat(), project_id, *scope_params)
            self._execute_query(query, params)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update sequence count for project {project_id}: {e}")
            raise RepositoryError(f"Failed to update sequence count: {e}") from e
    
    def update_analysis_count(self, project_id: ProjectId, delta: int) -> bool:
        """Update analysis count for a project."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = """
                UPDATE projects 
                SET analysis_count = analysis_count + ?, modified_date = ?
                WHERE id = ?
            """ + scope_sql
            
            params = (delta, datetime.now().isoformat(), project_id, *scope_params)
            self._execute_query(query, params)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update analysis count for project {project_id}: {e}")
            raise RepositoryError(f"Failed to update analysis count: {e}") from e
    
    def search_projects(self, search_term: str) -> builtins.list[Project]:
        """Search projects by name or description."""
        try:
            scope_sql, scope_params = self._scope_and()
            query = """
                SELECT * FROM projects 
                WHERE (name ILIKE ? OR description ILIKE ?)
            """ + scope_sql + """
                ORDER BY modified_date DESC
            """
            
            search_pattern = f"%{search_term}%"
            result = self._execute_query(
                query, (search_pattern, search_pattern, *scope_params)
            )
            
            return [Project.from_dict(row) for row in result]
            
        except Exception as e:
            self.logger.error(f"Failed to search projects: {e}")
            raise RepositoryError(f"Failed to search projects: {e}") from e
    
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