"""Pages package initialization."""

from .analysis_page import AnalysisPage
from .dashboard_page import DashboardPage
from .export_page import ExportPage
from .graph_analysis_page import GraphAnalysisPage
from .help_page import HelpPage
from .pattern_matching_page import PatternMatchingPage
from .projects_page import ProjectsPage
from .reports_page import ReportsPage
from .sequence_management_page import SequenceManagementPage
from .settings_page import SettingsPage
from .visualization_page import VisualizationPage
from .workspace_page import WorkspacePage

__all__ = [
    'AnalysisPage',
    'DashboardPage',
    'ExportPage',
    'GraphAnalysisPage',
    'HelpPage',
    'PatternMatchingPage',
    'ProjectsPage',
    'ReportsPage',
    'SequenceManagementPage',
    'SettingsPage',
    'VisualizationPage',
    'WorkspacePage',
]
