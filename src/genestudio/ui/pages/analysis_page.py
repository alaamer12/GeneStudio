"""Analysis page - comprehensive analysis tools with parameter configuration and async execution."""

import contextlib
from typing import Any

import customtkinter as ctk

from genestudio.ui.components import (
    EmptyAnalyses,
    LinearProgress,
    PrimaryButton,
    SkeletonText,
    show_error,
    show_info,
    show_success,
)
from genestudio.ui.components.themed_tooltips import (
    TooltipTemplates,
    create_info_button_with_tooltip,
    create_status_tooltip,
    create_tooltip,
    create_validation_tooltip,
)
from genestudio.ui.theme_manager import get_font
from genestudio.ui.viewmodels.analysis_viewmodel import AnalysisViewModel


class AnalysisPage(ctk.CTkFrame):
    """Analysis tools page with real parameter configuration and execution."""
    
    def __init__(self, parent: Any) -> None:
        super().__init__(parent, fg_color="transparent")
        
        # Initialize ViewModel
        self.viewmodel = AnalysisViewModel()
        self.viewmodel.add_observer(self._on_state_changed)

        # Created later by _create_results_area; observers can fire before then
        self.progress_bar: LinearProgress | None = None
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Create UI components
        self._create_sidebar()
        self._create_main_area()
        
        # Load initial data
        self.after(100, self._initialize_analysis)
    
    def _create_sidebar(self) -> None:
        """Create analysis types sidebar."""
        self.sidebar = ctk.CTkFrame(self, width=220)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=10)
        
        # Header with info button
        header_container = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_container.pack(padx=15, pady=15, anchor="w", fill="x")
        
        header_label = ctk.CTkLabel(
            header_container,
            text="Analysis Types",
            font=get_font("default", weight="bold", size=14)
        )
        header_label.pack(side="left", anchor="w")
        
        # Info button for analysis types
        analysis_info_button, _analysis_info_tooltip = create_info_button_with_tooltip(
            header_container,
            "Bioinformatics Analysis Types\n\n"
            "Available computational analyses:\n"
            "• GC Content: Calculate nucleotide composition\n"
            "• Pattern Matching: Find sequence motifs using Boyer-Moore\n"
            "• Translation: Convert DNA/RNA to amino acids\n"
            "• Reverse Complement: Generate complementary strand\n"
            "• Suffix Array: Build search index for pattern finding\n"
            "• Overlap Graph: Analyze sequence relationships\n\n"
            "Each analysis has configurable parameters and validates input sequences."
        )
        analysis_info_button.pack(side="left", padx=(10, 0))
        
        # Analysis type buttons (will be populated from ViewModel)
        self.analysis_buttons_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.analysis_buttons_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Initially show loading
        self._show_sidebar_loading()
    
    def _create_main_area(self) -> None:
        """Create main analysis configuration and results area."""
        self.main_area = ctk.CTkFrame(self)
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        
        # Initially show empty state
        self._show_empty_analysis_state()
    
    def _show_sidebar_loading(self) -> None:
        """Show loading state in sidebar."""
        for widget in self.analysis_buttons_frame.winfo_children():
            widget.destroy()
        
        # Show skeleton text for loading
        for _i in range(6):
            skeleton = SkeletonText(self.analysis_buttons_frame, lines=1, width=180)
            skeleton.pack(fill="x", pady=2)
    
    def _show_empty_analysis_state(self) -> None:
        """Show empty state when no analysis is selected."""
        # Clear main area
        for widget in self.main_area.winfo_children():
            widget.destroy()
        
        # Show empty analyses state
        EmptyAnalyses(
            self.main_area,
            on_run_analysis=self._handle_select_first_analysis,
            on_view_templates=self._handle_view_templates
        ).pack(fill="both", expand=True)
    
    def _initialize_analysis(self) -> None:
        """Initialize analysis page with available types."""
        # This would typically load available analysis types
        # For now, we'll use the types from ViewModel
        analysis_types = self.viewmodel.get_state('analysis_types', [])
        self._update_analysis_types(analysis_types)
    
    def _on_state_changed(self, key: str | None, value: Any) -> None:
        """Handle ViewModel state changes."""
        if key == 'analysis_types':
            self._update_analysis_types(value)
        elif key == 'selected_analysis_type':
            self._update_selected_analysis(value)
        elif key == 'analysis_parameters':
            self._update_parameter_display()
        elif key == 'parameter_errors':
            self._update_parameter_errors(value)
        elif key == 'running_analyses':
            self._update_running_analyses(value)
        elif key == 'current_results':
            self._update_results_display(value)
        elif key == 'loading':
            self._update_loading_state(value)
        elif key == 'current_project':
            from genestudio.ui.components import set_footer_info
            set_footer_info(
                value.name if value else "No project loaded"
            )
    
    def _update_analysis_types(self, analysis_types: list[dict[str, Any]]) -> None:
        """Update sidebar with available analysis types."""
        # Clear current buttons
        for widget in self.analysis_buttons_frame.winfo_children():
            widget.destroy()
        
        if not analysis_types:
            return
        
        # Create buttons for each analysis type
        for analysis_type in analysis_types:
            button = ctk.CTkButton(
                self.analysis_buttons_frame,
                text=f"{analysis_type.get('icon', '🔬')} {analysis_type['name']}",
                anchor="w",
                fg_color="transparent",
                hover_color=("gray70", "gray30"),
                command=lambda at=analysis_type: self._select_analysis_type(at)
            )
            button.pack(fill="x", pady=2)
            
            # Add tooltip to analysis type button
            analysis_tooltips = {
                'gc_content': TooltipTemplates.algorithm_info(
                    'GC Content Analysis',
                    'Calculates the percentage of Guanine (G) and Cytosine (C) nucleotides in DNA sequences.',
                    'O(n) where n is sequence length'
                ),
                'pattern_matching': TooltipTemplates.algorithm_info(
                    'Pattern Matching',
                    'Finds occurrences of specific patterns in sequences using Boyer-Moore algorithm.',
                    'O(n/m) average case, O(nm) worst case'
                ),
                'translation': TooltipTemplates.algorithm_info(
                    'DNA/RNA Translation',
                    'Converts nucleotide sequences to amino acid sequences using genetic code.',
                    'O(n) where n is sequence length'
                ),
                'reverse_complement': TooltipTemplates.algorithm_info(
                    'Reverse Complement',
                    'Generates the reverse complement of DNA sequences (A↔T, G↔C).',
                    'O(n) where n is sequence length'
                ),
                'suffix_array': TooltipTemplates.algorithm_info(
                    'Suffix Array Construction',
                    'Builds suffix array for efficient pattern searching and sequence analysis.',
                    'O(n log n) construction, O(m log n) search'
                ),
                'overlap_graph': TooltipTemplates.algorithm_info(
                    'Overlap Graph Analysis',
                    'Constructs overlap graph showing relationships between sequence fragments.',
                    'O(n²) for n sequences'
                )
            }
            
            analysis_id = analysis_type.get('id', '')
            tooltip_text = analysis_tooltips.get(analysis_id, analysis_type.get('description', 'Click to select this analysis type'))
            create_tooltip(button, tooltip_text)
    
    def _select_analysis_type(self, analysis_type: dict[str, Any]) -> None:
        """Select an analysis type."""
        self.viewmodel.select_analysis_type(analysis_type['id'])
    
    def _update_selected_analysis(self, analysis_type: dict[str, Any] | None) -> None:
        """Update main area with selected analysis configuration."""
        if analysis_type is None:
            self._show_empty_analysis_state()
            return
        
        # Clear main area
        for widget in self.main_area.winfo_children():
            widget.destroy()
        
        # Create analysis configuration interface
        self._create_analysis_interface(analysis_type)
    
    def _create_analysis_interface(self, analysis_type: dict[str, Any]) -> None:
        """Create interface for configuring and running analysis."""
        # Header
        header_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=20)
        
        # Analysis title and description
        title_label = ctk.CTkLabel(
            header_frame,
            text=f"{analysis_type.get('icon', '🔬')} {analysis_type['name']}",
            font=get_font("default", weight="bold", size=20)
        )
        title_label.pack(side="left")
        
        # Run button
        self.run_button = PrimaryButton(
            header_frame,
            text="▶️ Run Analysis",
            width=150,
            command=self._handle_run_analysis
        )
        self.run_button.pack(side="right")
        
        # Add tooltip to run button
        create_tooltip(
            self.run_button,
            "Execute the selected analysis on chosen sequences with current parameters. "
            "Requires at least one sequence to be selected and valid parameters."
        )
        
        # Description
        if analysis_type.get('description'):
            desc_label = ctk.CTkLabel(
                self.main_area,
                text=analysis_type['description'],
                font=get_font("default", size=12),
                text_color="gray",
                wraplength=600,
                justify="left"
            )
            desc_label.pack(anchor="w", padx=20, pady=(0, 20))
        
        # Sequence selection
        self._create_sequence_selection()
        
        # Parameter configuration
        self._create_parameter_configuration(analysis_type)
        
        # Results area
        self._create_results_area()
    
    def _create_sequence_selection(self) -> None:
        """Create sequence selection interface."""
        seq_frame = ctk.CTkFrame(self.main_area)
        seq_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        # Sequence selection header with info button
        seq_header_container = ctk.CTkFrame(seq_frame, fg_color="transparent")
        seq_header_container.pack(padx=20, pady=(15, 10), anchor="w", fill="x")
        
        seq_header_label = ctk.CTkLabel(
            seq_header_container,
            text="Sequence Selection",
            font=get_font("default", weight="bold", size=14)
        )
        seq_header_label.pack(side="left", anchor="w")
        
        # Info button for sequence selection
        seq_info_button, _seq_info_tooltip = create_info_button_with_tooltip(
            seq_header_container,
            "Sequence Selection\n\n"
            "Choose which sequences to analyze:\n"
            "• Select one or more sequences from your project\n"
            "• Each sequence shows header and length information\n"
            "• Analysis will be performed on all selected sequences\n"
            "• Results will be generated for each sequence individually\n\n"
            "Note: Some analyses may have sequence type requirements (DNA, RNA, or Protein)."
        )
        seq_info_button.pack(side="left", padx=(10, 0))
        
        # Available sequences (would be populated from ViewModel)
        available_sequences = self.viewmodel.get_state('available_sequences', [])
        
        if not available_sequences:
            # Show message about no sequences
            no_seq_label = ctk.CTkLabel(
                seq_frame,
                text="No sequences available. Please load sequences first.",
                text_color="gray"
            )
            no_seq_label.pack(padx=20, pady=(0, 15))
        else:
            # Create sequence selection interface
            seq_scroll = ctk.CTkScrollableFrame(seq_frame, height=100)
            seq_scroll.pack(fill="x", padx=20, pady=(0, 15))
            
            for sequence in available_sequences:
                seq_checkbox = ctk.CTkCheckBox(
                    seq_scroll,
                    text=f"{sequence.header} ({len(sequence.sequence)} bp)",
                    command=lambda s=sequence: self._toggle_sequence_selection(s)
                )
                seq_checkbox.pack(anchor="w", pady=2)
                
                # Add tooltip to sequence checkbox
                create_tooltip(
                    seq_checkbox,
                    f"Sequence: {sequence.header}\n"
                    f"Length: {len(sequence.sequence)} base pairs\n"
                    f"Type: {getattr(sequence, 'sequence_type', 'Unknown').upper()}\n\n"
                    f"Click to include this sequence in the analysis."
                )
    
    def _create_parameter_configuration(self, analysis_type: dict[str, Any]) -> None:
        """Create parameter configuration interface."""
        params_frame = ctk.CTkFrame(self.main_area)
        params_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        # Parameters header with info button
        params_header_container = ctk.CTkFrame(params_frame, fg_color="transparent")
        params_header_container.pack(padx=20, pady=(15, 10), anchor="w", fill="x")
        
        params_header_label = ctk.CTkLabel(
            params_header_container,
            text="Parameters",
            font=get_font("default", weight="bold", size=14)
        )
        params_header_label.pack(side="left", anchor="w")
        
        # Info button for parameters
        params_info_button, _params_info_tooltip = create_info_button_with_tooltip(
            params_header_container,
            "Analysis Parameters\n\n"
            "Configure algorithm-specific settings:\n"
            "• Required parameters (*) must be provided\n"
            "• Optional parameters have default values\n"
            "• Hover over fields for format requirements\n"
            "• Invalid parameters will show error messages\n\n"
            "Parameter types:\n"
            "• Text: String values (patterns, names)\n"
            "• Numbers: Integer or decimal values\n"
            "• Choices: Select from predefined options\n"
            "• Checkboxes: Enable/disable features"
        )
        params_info_button.pack(side="left", padx=(10, 0))
        
        # Parameter widgets
        self.parameter_widgets: dict[str, ctk.CTkBaseClass] = {}
        parameters = analysis_type.get('parameters', [])
        
        for param in parameters:
            self._create_parameter_widget(params_frame, param)
    
    def _create_parameter_widget(self, parent: Any, param: dict[str, Any]) -> None:
        """Create a widget for a single parameter."""
        param_frame = ctk.CTkFrame(parent, fg_color="transparent")
        param_frame.pack(fill="x", padx=20, pady=5)
        
        # Parameter label
        label_text = param['label']
        if param.get('required', False):
            label_text += " *"
        
        param_label = ctk.CTkLabel(
            param_frame,
            text=label_text,
            font=get_font("default", size=11)
        )
        param_label.pack(anchor="w", pady=(0, 2))
        
        # Parameter widget based on type
        param_type = param.get('type', 'string')
        param_name = param['name']
        
        if param_type == 'string':
            widget = ctk.CTkEntry(
                param_frame,
                placeholder_text=param.get('description', ''),
                height=30
            )
            if param.get('default'):
                widget.insert(0, str(param['default']))
            
            # Add validation tooltip for string parameters
            validation_text = param.get('validation_help', f"Enter {param['label'].lower()}")
            if param.get('example'):
                validation_text += f"\nExample: {param['example']}"
            create_validation_tooltip(widget, validation_text)
        
        elif param_type == 'integer':
            widget = ctk.CTkEntry(
                param_frame,
                placeholder_text=f"Default: {param.get('default', '')}",
                height=30
            )
            if param.get('default') is not None:
                widget.insert(0, str(param['default']))
            
            # Add validation tooltip for integer parameters
            min_val = param.get('min', 'No minimum')
            max_val = param.get('max', 'No maximum')
            create_validation_tooltip(
                widget,
                TooltipTemplates.validation_format(
                    param['label'],
                    f"Integer value (Min: {min_val}, Max: {max_val})",
                    str(param.get('default', '1'))
                )
            )
        
        elif param_type == 'boolean':
            widget = ctk.CTkCheckBox(
                param_frame,
                text=param.get('description', ''),
                command=lambda: self._update_parameter(param_name, widget.get())
            )
            if param.get('default', False):
                widget.select()
            
            # Add tooltip for boolean parameters
            create_tooltip(
                widget,
                f"{param['label']}: {param.get('description', 'Enable or disable this option')}"
            )
        
        elif param_type == 'choice':
            choices = param.get('choices', [])
            widget = ctk.CTkOptionMenu(
                param_frame,
                values=[str(choice) for choice in choices],
                command=lambda value: self._update_parameter(param_name, value)
            )
            if param.get('default') is not None:
                widget.set(str(param['default']))
            
            # Add tooltip for choice parameters
            choices_text = ', '.join(str(c) for c in choices)
            create_tooltip(
                widget,
                f"{param['label']}: Select from available options\n"
                f"Choices: {choices_text}"
            )
        
        else:
            # Default to string entry
            widget = ctk.CTkEntry(
                param_frame,
                placeholder_text=param.get('description', ''),
                height=30
            )
            
            # Add generic tooltip
            create_validation_tooltip(
                widget,
                f"Enter value for {param['label']}: {param.get('description', 'Parameter value')}"
            )
        
        widget.pack(fill="x", pady=(0, 5))
        
        # Bind change events for non-checkbox widgets
        if param_type != 'boolean' and param_type != 'choice':
            widget.bind("<KeyRelease>", lambda e: self._update_parameter(param_name, widget.get()))
        
        # Store widget reference
        self.parameter_widgets[param_name] = widget
        
        # Description
        if param.get('description') and param_type != 'boolean':
            desc_label = ctk.CTkLabel(
                param_frame,
                text=param['description'],
                font=get_font("default", size=9),
                text_color="gray"
            )
            desc_label.pack(anchor="w", pady=(0, 5))
    
    def _create_results_area(self) -> None:
        """Create results display area."""
        self.results_frame = ctk.CTkFrame(self.main_area)
        self.results_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Results header with info button
        results_header = ctk.CTkFrame(self.results_frame, fg_color="transparent")
        results_header.pack(fill="x", padx=20, pady=(15, 10))
        
        results_header_label = ctk.CTkLabel(
            results_header,
            text="Results",
            font=get_font("default", weight="bold", size=14)
        )
        results_header_label.pack(side="left")
        
        # Info button for results
        results_info_button, _results_info_tooltip = create_info_button_with_tooltip(
            results_header,
            "Analysis Results\n\n"
            "View computational analysis outputs:\n"
            "• Results appear after successful analysis execution\n"
            "• Each selected sequence generates individual results\n"
            "• Progress bar shows analysis status during execution\n"
            "• Results can be exported to various formats\n\n"
            "Result types:\n"
            "• Numerical values (GC content, match counts)\n"
            "• Sequence data (translations, complements)\n"
            "• Structural data (graphs, arrays)\n"
            "• Performance metrics (execution time, memory usage)"
        )
        results_info_button.pack(side="left", padx=(10, 0))
        
        # Progress bar (initially hidden)
        self.progress_bar = LinearProgress(
            results_header,
            mode="indeterminate"
        )
        
        # Add tooltip to progress bar
        create_status_tooltip(
            self.progress_bar,
            lambda: "Analysis in progress... Please wait for completion. "
                    "Complex analyses may take several minutes depending on sequence length and parameters."
        )
        
        # Results content
        self.results_text = ctk.CTkTextbox(
            self.results_frame,
            font=get_font("monospace", size=11),
            state="disabled"
        )
        self.results_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Add tooltip to results text area
        create_status_tooltip(
            self.results_text,
            lambda: "Analysis Results Display\n\n"
                    "Shows formatted output from bioinformatics analyses. "
                    "Results are displayed in monospace font for proper alignment of data tables and sequences. "
                    "Right-click to copy results to clipboard."
        )
        
        # Initial message
        self._update_results_text("Results will appear here after running analysis...")
    
    def _toggle_sequence_selection(self, sequence: Any) -> None:
        """Toggle sequence selection."""
        selected_sequences = self.viewmodel.get_state('selected_sequences', [])
        
        if sequence.id in [s.id for s in selected_sequences]:
            # Remove from selection
            selected_sequences = [s for s in selected_sequences if s.id != sequence.id]
        else:
            # Add to selection
            selected_sequences.append(sequence)
        
        self.viewmodel.update_state('selected_sequences', selected_sequences)
    
    def _update_parameter(self, param_name: str, value: Any) -> None:
        """Update parameter value in ViewModel."""
        current_params = self.viewmodel.get_state('analysis_parameters', {})
        current_params[param_name] = value
        self.viewmodel.update_state('analysis_parameters', current_params)
    
    def _update_parameter_display(self) -> None:
        """Update parameter widgets with current values."""
        parameters = self.viewmodel.get_state('analysis_parameters', {})
        
        for param_name, widget in self.parameter_widgets.items():
            if param_name in parameters:
                value = parameters[param_name]
                
                if isinstance(widget, ctk.CTkEntry):
                    current_value = widget.get()
                    if current_value != str(value):
                        widget.delete(0, "end")
                        widget.insert(0, str(value))
                elif isinstance(widget, ctk.CTkCheckBox):
                    if value != widget.get():
                        if value:
                            widget.select()
                        else:
                            widget.deselect()
                elif isinstance(widget, ctk.CTkOptionMenu):
                    widget.set(str(value))
    
    def _update_parameter_errors(self, errors: dict[str, str]) -> None:
        """Update parameter error display."""
        # This would highlight parameters with errors
        # For now, we'll just show error messages
        if errors:
            error_messages = []
            for param, error in errors.items():
                error_messages.append(f"{param}: {error}")
            
            show_error("Parameter errors:\n" + "\n".join(error_messages))
    
    def _update_running_analyses(self, running_analyses: list[Any]) -> None:
        """Update display of running analyses."""
        progress_bar = self.progress_bar
        if progress_bar is None:
            return
        if running_analyses:
            # Show progress bar
            progress_bar.pack(side="right", padx=(10, 0))
            progress_bar.start_indeterminate()
            
            # Update run button
            if hasattr(self, 'run_button'):
                self.run_button.configure(text="⏳ Running...", state="disabled")
        else:
            # Hide progress bar
            progress_bar.pack_forget()
            progress_bar.stop_indeterminate()

            # Update run button
            if hasattr(self, 'run_button'):
                self.run_button.configure(text="▶️ Run Analysis", state="normal")
    
    def _update_results_display(self, results: dict[str, Any] | None) -> None:
        """Update results display."""
        if results is None:
            self._update_results_text("Results will appear here after running analysis...")
        else:
            # Format and display results
            formatted_results = self._format_results(results)
            self._update_results_text(formatted_results)
    
    def _update_results_text(self, text: str) -> None:
        """Update results text widget."""
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("1.0", text)
        self.results_text.configure(state="disabled")
    
    def _format_results(self, results: dict[str, Any]) -> str:
        """Format analysis results for display."""
        formatted = "Analysis Results\n"
        formatted += "=" * 50 + "\n\n"
        
        for key, value in results.items():
            if isinstance(value, dict):
                formatted += f"{key.title()}:\n"
                for sub_key, sub_value in value.items():
                    formatted += f"  {sub_key}: {sub_value}\n"
                formatted += "\n"
            elif isinstance(value, list):
                formatted += f"{key.title()}:\n"
                for i, item in enumerate(value, 1):
                    formatted += f"  {i}. {item}\n"
                formatted += "\n"
            else:
                formatted += f"{key.title()}: {value}\n"
        
        return formatted
    
    def _update_loading_state(self, loading: bool) -> None:
        """Update loading state display."""
        progress_bar = self.progress_bar
        if progress_bar is None:
            return
        if loading:
            progress_bar.pack(side="right", padx=(10, 0))
            progress_bar.start_indeterminate()
        else:
            progress_bar.pack_forget()
            progress_bar.stop_indeterminate()
    
    # Event handlers
    def _handle_select_first_analysis(self) -> None:
        """Handle selecting the first available analysis type."""
        analysis_types = self.viewmodel.get_state('analysis_types', [])
        if analysis_types:
            self._select_analysis_type(analysis_types[0])
    
    def _handle_view_templates(self) -> None:
        """Show analysis template presets and apply the chosen one."""
        templates = self.viewmodel.list_templates()
        if not templates:
            show_info("No analysis templates available")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title("Analysis Templates")
        dialog.geometry("480x400")
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Analysis Templates",
                     font=get_font("default", weight="bold", size=16)
                     ).pack(padx=20, pady=(15, 5), anchor="w")

        scroll = ctk.CTkScrollableFrame(dialog)
        scroll.pack(fill="both", expand=True, padx=15, pady=10)

        for tpl in templates:
            card = ctk.CTkFrame(scroll)
            card.pack(fill="x", pady=6, padx=5)
            ctk.CTkLabel(card, text=tpl["name"],
                         font=get_font("default", weight="bold", size=12), anchor="w"
                         ).pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(card, text=(
                f"{tpl['description']}  •  type: {tpl['analysis_type']}"
            ), font=get_font("default", size=10), anchor="w", justify="left",
                text_color="gray").pack(fill="x", padx=12)
            PrimaryButton(
                card, text="Apply", width=90,
                command=lambda t=tpl["id"], d=dialog: self._apply_template(t, d),
            ).pack(padx=12, pady=(4, 10), anchor="e")
    
    def _handle_run_analysis(self) -> None:
        """Handle run analysis button click."""
        # Validate that sequences are selected
        selected_sequences = self.viewmodel.get_state('selected_sequences', [])
        if not selected_sequences:
            show_error("Please select at least one sequence for analysis")
            return
        
        # Validate parameters
        analysis_type = self.viewmodel.get_state('selected_analysis_type')
        parameters = self.viewmodel.get_state('analysis_parameters', {})
        
        if analysis_type:
            # Run analysis through ViewModel
            self.viewmodel.run_analysis(
                analysis_type['id'],
                selected_sequences,
                parameters
            )
    
    def _apply_template(self, template_id: str, dialog: Any) -> None:
        """Apply a template preset and close the picker."""
        if self.viewmodel.apply_template(template_id):
            show_success("Template applied")
            dialog.destroy()
        else:
            show_error("Failed to apply template")

    def set_current_project(self, project_id: int) -> None:
        """Set the current project for analysis operations."""
        self.viewmodel.set_current_project(project_id)
    
    def handle_navigation_context(self, context: dict[str, Any]) -> None:
        """Deep-link entry point (search results, notifications)."""
        if context.get("project_id"):
            self.viewmodel.set_current_project(context["project_id"])

    def cleanup(self) -> None:
        """Cleanup resources when page is destroyed."""
        if hasattr(self, 'viewmodel'):
            self.viewmodel.cleanup()
    
    def __del__(self) -> None:
        """Destructor to ensure cleanup."""
        with contextlib.suppress(Exception):
            self.cleanup()
