"""Components package initialization."""

from .buttons import ButtonGroup, DangerButton, IconButton, PrimaryButton, SecondaryButton
from .cards import ActionCard, InfoCard, StatCard
from .chart_engine import AnimationScheduler, ChartCanvas
from .charts import AreaChart, DonutChart, PieChart
from .confirmation_dialog import ConfirmDialog as NewConfirmDialog
from .confirmation_dialog import (
    DestructiveActionDialog,
    SaveChangesDialog,
    show_confirm_dialog,
    show_destructive_dialog,
    show_input_dialog,
)
from .confirmation_dialog import InputDialog as NewInputDialog
from .empty_states import (
    EmptyActivity,
    EmptyAnalyses,
    EmptyDashboard,
    EmptyError,
    EmptyProjects,
    EmptyReports,
    EmptyResults,
    EmptySearch,
    EmptySequences,
    EmptySettings,
    EmptyState,
    EmptyVisualization,
    EmptyWorkspace,
)
from .error_boundary import ErrorBoundary, ErrorFallback, with_error_boundary
from .footer import Footer, set_footer_info, set_footer_instance, set_footer_status
from .header import Header
from .loading_indicators import CircularProgress, LinearProgress, LoadingOverlay
from .loading_indicators import ProgressDialog as NewProgressDialog
from .modals import ConfirmDialog, InputDialog, Modal, ProgressDialog
from .navigation import NavigationSidebar
from .plots import GCContentPlot, InteractivePlotCanvas, NucleotideDistributionPlot, PlotCanvas

# New UX Components
from .skeleton_loader import SkeletonCard, SkeletonList, SkeletonTable, SkeletonText
from .tables import DataTable
from .toast_notifications import (
    clear_all_toasts,
    set_toast_container,
    show_error,
    show_info,
    show_success,
    show_warning,
)
from .visualization_3d import Enhanced3DVisualization, Visualization3D

__all__ = [
    # Existing components
    'NavigationSidebar',
    'Header',
    'Footer',
    'set_footer_instance',
    'set_footer_info',
    'set_footer_status',
    'PrimaryButton',
    'SecondaryButton',
    'DangerButton',
    'IconButton',
    'ButtonGroup',
    'StatCard',
    'InfoCard',
    'ActionCard',
    'DataTable',
    'Modal',
    'ConfirmDialog',
    'InputDialog',
    'ProgressDialog',
    'PlotCanvas',
    'InteractivePlotCanvas',
    'GCContentPlot',
    'NucleotideDistributionPlot',
    'PieChart',
    'DonutChart',
    'AreaChart',
    'ChartCanvas',
    'AnimationScheduler',
    'Visualization3D',
    'Enhanced3DVisualization',
    
    # New UX components
    'SkeletonCard',
    'SkeletonTable',
    'SkeletonText',
    'SkeletonList',
    'LinearProgress',
    'CircularProgress',
    'LoadingOverlay',
    'NewProgressDialog',
    'show_success',
    'show_error',
    'show_info',
    'show_warning',
    'clear_all_toasts',
    'set_toast_container',
    'ErrorBoundary',
    'ErrorFallback',
    'with_error_boundary',
    'EmptyState',
    'EmptyDashboard',
    'EmptyProjects',
    'EmptySequences',
    'EmptyAnalyses',
    'EmptyResults',
    'EmptyReports',
    'EmptySearch',
    'EmptyWorkspace',
    'EmptyVisualization',
    'EmptyActivity',
    'EmptySettings',
    'EmptyError',
    'NewConfirmDialog',
    'DestructiveActionDialog',
    'SaveChangesDialog',
    'NewInputDialog',
    'show_confirm_dialog',
    'show_destructive_dialog',
    'show_input_dialog',
]
