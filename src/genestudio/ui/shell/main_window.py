"""Enterprise main window with multi-page navigation."""

import contextlib
from typing import Any

import customtkinter as ctk

from genestudio.services.session import get_session
from genestudio.ui.components import (
    Footer,
    Header,
    NavigationSidebar,
    set_footer_instance,
    set_toast_container,
)
from genestudio.ui.components.lock_screen import LockScreen
from genestudio.ui.pages import (
    AnalysisPage,
    DashboardPage,
    ExportPage,
    GraphAnalysisPage,
    HelpPage,
    PatternMatchingPage,
    ReportsPage,
    SequenceManagementPage,
    SettingsPage,
    VisualizationPage,
    WorkspacePage,
)
from genestudio.ui.pages.projects_page import ProjectsPage
from genestudio.ui.shell.navigation import set_navigator
from genestudio.ui.shell.page_manager import PageManager
from genestudio.ui.viewmodels.account_viewmodel import AccountViewModel
from genestudio.ui.window_state_manager import WindowStateManager


class MainWindowPro(ctk.CTk):
    """Enterprise-grade main window with multi-page navigation."""
    
    def __init__(self) -> None:
        super().__init__()
        
        # Hide window completely during initialization to prevent flickering
        self.withdraw()
        self.overrideredirect(True)  # Remove window decorations temporarily
        
        # Window state manager
        self.window_state_manager = WindowStateManager()
        
        # Window configuration
        self.title("GeneStudio Pro - Enterprise DNA Sequence Analysis")
        
        # Set up window state management (minimum size, restore state)
        self.window_state_manager.restore_window_state(self)
        self.window_state_manager.setup_window_callbacks(self)
        
        # Configure grid
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # Account session + idle-lock plumbing (FR-7.5)
        self.session = get_session()
        self.account_viewmodel = AccountViewModel()
        self.account_viewmodel.add_observer(self._on_account_vm_state)
        self._lock_screen: LockScreen | None = None
        self._bind_activity_tracking()

        # Header
        self.header = Header(
            self,
            on_search_result=self._on_search_result,
            account_viewmodel=self.account_viewmodel,
            on_account_changed=self._on_account_changed,
        )
        self.header.grid(row=0, column=0, columnspan=2, sticky="ew")
        
        # Navigation sidebar
        self.navigation = NavigationSidebar(self, on_navigate=self._on_navigate)
        self.navigation.grid(row=1, column=0, sticky="nsew")
        
        # Content area
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(0, weight=1)
        
        # Page manager
        self.page_manager = PageManager(content_frame)
        
        # Register all pages
        self._register_pages()
        
        # Footer
        self.footer = Footer(self)
        self.footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        set_footer_instance(self.footer)
        
        # Set up toast notification container + shell navigator
        set_toast_container(self)
        set_navigator(self._on_navigate)
        
        # Initialize with dashboard page to avoid lazy loading flicker
        self.page_manager.show_page("dashboard")
        
        # Show last active page or dashboard by default
        last_page = self.window_state_manager.get_last_page()
        if last_page != "dashboard":
            self.page_manager.show_page(last_page)
        self.navigation.set_active_page(last_page)
        
        # Show window after all initialization is complete
        self.after(50, self._show_window_after_init)
        self.after(30_000, self._poll_idle_lock)
        
    # -- account / session -------------------------------------------------

    def _bind_activity_tracking(self) -> None:
        """Any key press or click counts as activity for idle lock."""
        self.bind_all("<KeyPress>", lambda e: self.session.touch(), add="+")
        self.bind_all("<Button-1>", lambda e: self.session.touch(), add="+")

    def _poll_idle_lock(self) -> None:
        """Lock the session after the configured idle timeout."""
        try:
            from genestudio.services.settings_service import SettingsService
            timeout_minutes = SettingsService().get_int_setting(
                "session_idle_timeout_minutes", 15
            )
        except Exception:
            timeout_minutes = 15
        if (self.session.is_signed_in and not self.session.is_locked
                and self.session.idle_seconds > timeout_minutes * 60):
            self.account_viewmodel.lock()
        self.after(30_000, self._poll_idle_lock)

    def _on_account_vm_state(self, key: str, value: Any) -> None:
        if key == "locked":
            self._sync_lock_screen(bool(value))

    def _sync_lock_screen(self, locked: bool) -> None:
        if locked and self._lock_screen is None:
            self._lock_screen = LockScreen(self, self.account_viewmodel)
            self._lock_screen.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._lock_screen.lift()
        elif not locked and self._lock_screen is not None:
            self._lock_screen.destroy()
            self._lock_screen = None

    def _on_account_changed(self) -> None:
        """Rebuild all pages so viewmodels pick up the new account scope."""
        current = self.page_manager.current_page or "dashboard"
        for page in self.page_manager.pages.values():
            with contextlib.suppress(Exception):
                page.destroy()
        self.page_manager.pages.clear()
        self.page_manager.current_page = None
        self.page_manager.show_page(current)
        self.navigation.set_active_page(current)
        
    def _register_pages(self) -> None:
        """Register all application pages."""
        self.page_manager.register_page("dashboard", DashboardPage)
        self.page_manager.register_page("projects", ProjectsPage)
        self.page_manager.register_page("workspace", WorkspacePage)
        self.page_manager.register_page("analysis", AnalysisPage)
        self.page_manager.register_page("pattern_matching", PatternMatchingPage)
        self.page_manager.register_page("sequence_management", SequenceManagementPage)
        self.page_manager.register_page("visualization", VisualizationPage)
        self.page_manager.register_page("graph_analysis", GraphAnalysisPage)
        self.page_manager.register_page("reports", ReportsPage)
        self.page_manager.register_page("export", ExportPage)
        self.page_manager.register_page("settings", SettingsPage)
        self.page_manager.register_page("help", HelpPage)
        
    def _on_navigate(self, page_id: str) -> None:
        """Handle navigation to a page."""
        # Update page
        self.page_manager.show_page(page_id)
        
        # Update navigation
        self.navigation.set_active_page(page_id)
        
        # Update header breadcrumb
        page_names = {
            "dashboard": "Dashboard",
            "projects": "Projects",
            "workspace": "Workspace",
            "analysis": "Analysis",
            "pattern_matching": "Pattern Matching",
            "sequence_management": "Sequence Management",
            "visualization": "Visualization",
            "graph_analysis": "Graph Analysis",
            "reports": "Reports",
            "export": "Export",
            "settings": "Settings",
            "help": "Help"
        }
        self.header.update_breadcrumb(page_names.get(page_id, page_id.title()))
        
        # Save last active page
        self.window_state_manager.save_last_page(page_id)
    
    def _on_search_result(self, navigation_info: dict[str, Any]) -> None:
        """Handle search result selection."""
        page = navigation_info.get('page')
        action = navigation_info.get('action')
        
        if page:
            # Navigate to the appropriate page
            self._on_navigate(page)
            
            # Deliver deep-link context to the page (open_project,
            # open_sequence, view_analysis actions from search results)
            page_widget = self.page_manager.pages.get(page)
            context = {
                "action": action,
                "id": navigation_info.get("id"),
                "project_id": navigation_info.get("project_id"),
                "sequence_id": navigation_info.get("sequence_id"),
            }
            if page_widget is not None and hasattr(page_widget, "handle_navigation_context"):
                page_widget.handle_navigation_context(context)
        
        # Update breadcrumb
        page_names = {
            "dashboard": "Dashboard",
            "projects": "Projects",
            "workspace": "Workspace",
            "analysis": "Analysis Tools",
            "pattern_matching": "Pattern Matching",
            "sequence_management": "Sequence Management",
            "visualization": "Visualizations",
            "graph_analysis": "Graph Analysis",
            "reports": "Reports",
            "export": "Export Data",
            "settings": "Settings",
            "help": "Help & Documentation"
        }
        
        page_title = page_names.get(page, page) if isinstance(page, str) else "Dashboard"
        self.header.update_breadcrumb(page_title)

        # Update footer
        self.footer.set_status(f"Viewing: {page_title}")
    
    def _show_window_after_init(self) -> None:
        """Show window after all initialization is complete."""
        # Restore window decorations
        self.overrideredirect(False)
        
        # Show the window
        self.deiconify()
        
        # Ensure proper window state
        self.lift()
        self.focus_force()
        
        # Apply any pending window state changes
        self.update_idletasks()
