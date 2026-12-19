"""Enhanced 3D visualization component with interactive controls."""

from collections.abc import Callable
from typing import Any

import customtkinter as ctk
import numpy as np

from genestudio.ui.components.chart_engine import ChartCanvas
from genestudio.ui.components.chart_engine.animation import LINEAR
from genestudio.ui.theme_manager import get_font


class Enhanced3DVisualization(ctk.CTkFrame):
    """Enhanced 3D visualization component with interactive controls."""
    
    def __init__(self, parent: Any, **kwargs: Any) -> None:
        super().__init__(parent, **kwargs)
        
        # Configuration
        self.interaction_config = {
            'rotation_enabled': True,
            'zoom_enabled': True,
            'selection_enabled': True,
            'animation_enabled': False
        }
        
        # Data storage
        self.plot_data: dict[str, Any] = {}
        self.selected_elements: list[Any] = []
        
        # Callbacks
        self.selection_callback: Callable[..., Any] | None = None
        self.update_callback: Callable[..., Any] | None = None
        
        # Figure/canvas/animation lifecycle owned by the chart engine
        # (decision 0001); aliases keep the legacy attribute API.
        self.chart = ChartCanvas(self, projection="3d", figsize=(8, 8), toolbar=False)
        self.chart.pack(fill="both", expand=True)
        self.figure = self.chart.figure
        self.ax = self.chart.ax
        self.canvas = self.chart.canvas

        # Add control panel
        self.control_panel = ctk.CTkFrame(self, height=50)
        self.control_panel.pack(fill="x", padx=5, pady=2, side="bottom")

        self._create_control_buttons()
        self._connect_events()

        # Animation state
        self.animation_active = False
        self._rot_anim_id: str | None = None

    def destroy(self) -> None:
        """Stop rotation tween and tear down the engine-owned figure."""
        chart = getattr(self, "chart", None)
        if chart is not None:
            chart.close()
        super().destroy()
    
    def _create_control_buttons(self) -> None:
        """Create 3D control buttons."""
        # Rotation controls
        ctk.CTkLabel(
            self.control_panel,
            text="Rotation:",
            font=get_font("default", size=10)
        ).pack(side="left", padx=5)
        
        self.rotate_x_btn = ctk.CTkButton(
            self.control_panel,
            text="↻ X",
            width=50,
            height=30,
            command=lambda: self._rotate_view('x', 15)
        )
        self.rotate_x_btn.pack(side="left", padx=2)
        
        self.rotate_y_btn = ctk.CTkButton(
            self.control_panel,
            text="↻ Y",
            width=50,
            height=30,
            command=lambda: self._rotate_view('y', 15)
        )
        self.rotate_y_btn.pack(side="left", padx=2)
        
        self.rotate_z_btn = ctk.CTkButton(
            self.control_panel,
            text="↻ Z",
            width=50,
            height=30,
            command=lambda: self._rotate_view('z', 15)
        )
        self.rotate_z_btn.pack(side="left", padx=2)
        
        # View presets
        ctk.CTkLabel(
            self.control_panel,
            text="View:",
            font=get_font("default", size=10)
        ).pack(side="left", padx=(20, 5))
        
        self.top_view_btn = ctk.CTkButton(
            self.control_panel,
            text="Top",
            width=60,
            height=30,
            command=lambda: self._set_view_preset('top')
        )
        self.top_view_btn.pack(side="left", padx=2)
        
        self.side_view_btn = ctk.CTkButton(
            self.control_panel,
            text="Side",
            width=60,
            height=30,
            command=lambda: self._set_view_preset('side')
        )
        self.side_view_btn.pack(side="left", padx=2)
        
        self.iso_view_btn = ctk.CTkButton(
            self.control_panel,
            text="Iso",
            width=60,
            height=30,
            command=lambda: self._set_view_preset('isometric')
        )
        self.iso_view_btn.pack(side="left", padx=2)
        
        # Animation toggle
        self.animate_btn = ctk.CTkButton(
            self.control_panel,
            text="🎬 Animate",
            width=80,
            height=30,
            command=self._toggle_animation
        )
        self.animate_btn.pack(side="left", padx=(20, 2))
        
        # Reset button
        self.reset_btn = ctk.CTkButton(
            self.control_panel,
            text="🏠 Reset",
            width=70,
            height=30,
            command=self._reset_view
        )
        self.reset_btn.pack(side="left", padx=2)
        
        # Export button
        self.export_btn = ctk.CTkButton(
            self.control_panel,
            text="💾 Export",
            width=70,
            height=30,
            command=self._export_3d_plot
        )
        self.export_btn.pack(side="right", padx=2)
    
    def _connect_events(self) -> None:
        """Connect matplotlib events."""
        self.canvas.mpl_connect('button_press_event', self._on_click)
        self.canvas.mpl_connect('motion_notify_event', self._on_hover)
    
    def configure_interactions(self, config: dict[str, Any]) -> None:
        """Configure interactive features."""
        self.interaction_config.update(config)
    
    def set_selection_callback(self, callback: Callable[..., Any]) -> None:
        """Set callback for element selection."""
        self.selection_callback = callback
    
    def set_update_callback(self, callback: Callable[..., Any]) -> None:
        """Set callback for updates."""
        self.update_callback = callback
    
    def plot_3d_scatter(self, x_data: Any, y_data: Any, z_data: Any, title: Any = "", **kwargs: Any) -> Any:
        """Create enhanced 3D scatter plot."""
        self.ax.clear()
        
        # Store data for interactions
        self.plot_data = {
            'type': '3d_scatter',
            'x_data': x_data,
            'y_data': y_data,
            'z_data': z_data,
            'title': title
        }
        
        # Enhanced styling options
        colors = kwargs.get('colors', '#3B8ED0')
        sizes = kwargs.get('sizes', 50)
        alpha = kwargs.get('alpha', 0.8)
        marker = kwargs.get('marker', 'o')
        
        scatter = self.ax.scatter(x_data, y_data, z_data, c=colors, marker=marker, 
                                s=sizes, alpha=alpha, edgecolors='black', linewidth=0.5)
        
        self._apply_3d_styling(title)
        self.canvas.draw()
        
        return scatter
    
    def plot_3d_surface(self, x_data: Any, y_data: Any, z_data: Any, title: Any = "", **kwargs: Any) -> Any:
        """Create enhanced 3D surface plot."""
        self.ax.clear()
        
        # Store data for interactions
        self.plot_data = {
            'type': '3d_surface',
            'x_data': x_data,
            'y_data': y_data,
            'z_data': z_data,
            'title': title
        }
        
        # Enhanced styling options
        cmap = kwargs.get('cmap', 'viridis')
        alpha = kwargs.get('alpha', 0.8)
        
        surface = self.ax.plot_surface(x_data, y_data, z_data, cmap=cmap, alpha=alpha,
                                     linewidth=0, antialiased=True)
        
        # Add contour lines if requested
        if kwargs.get('show_contours', False):
            self.ax.contour(x_data, y_data, z_data, zdir='z', offset=np.min(z_data), 
                          cmap=cmap, alpha=0.5)
        
        # Add colorbar
        if kwargs.get('show_colorbar', True):
            self.figure.colorbar(surface, ax=self.ax, shrink=0.5, aspect=20)
        
        self._apply_3d_styling(title)
        self.canvas.draw()
        
        return surface
    
    def plot_graph_3d(self, nodes: Any, edges: Any, title: Any = "Graph Visualization", **kwargs: Any) -> Any:
        """Plot enhanced 3D graph visualization."""
        self.ax.clear()
        
        # Store data for interactions
        self.plot_data = {
            'type': '3d_graph',
            'nodes': nodes,
            'edges': edges,
            'title': title
        }
        
        # Enhanced node styling
        node_color = kwargs.get('node_color', 'red')
        node_size = kwargs.get('node_size', 100)
        edge_color = kwargs.get('edge_color', 'blue')
        edge_alpha = kwargs.get('edge_alpha', 0.6)
        edge_width = kwargs.get('edge_width', 1)
        
        # Plot nodes with labels
        x = [node[0] for node in nodes]
        y = [node[1] for node in nodes]
        z = [node[2] for node in nodes]
        
        node_scatter = self.ax.scatter(x, y, z, c=node_color, marker='o', s=node_size,
                                     alpha=0.8, edgecolors='black', linewidth=1)
        
        # Add node labels if provided
        if kwargs.get('node_labels'):
            labels = kwargs['node_labels']
            for i, (xi, yi, zi) in enumerate(zip(x, y, z, strict=False)):
                if i < len(labels):
                    self.ax.text(xi, yi, zi, f'  {labels[i]}', fontsize=8)
        
        # Plot edges with enhanced styling
        edge_lines = []
        for edge in edges:
            start, end = edge
            if start < len(nodes) and end < len(nodes):
                line = self.ax.plot(
                    [nodes[start][0], nodes[end][0]],
                    [nodes[start][1], nodes[end][1]],
                    [nodes[start][2], nodes[end][2]],
                    color=edge_color, alpha=edge_alpha, linewidth=edge_width
                )[0]
                edge_lines.append(line)
        
        # Add graph metrics as text
        if kwargs.get('show_metrics', False):
            metrics_text = f"Nodes: {len(nodes)}\nEdges: {len(edges)}"
            self.ax.text2D(0.02, 0.98, metrics_text, transform=self.ax.transAxes,
                          verticalalignment='top', bbox=dict(boxstyle='round', 
                          facecolor='wheat', alpha=0.8))
        
        self._apply_3d_styling(title)
        self.canvas.draw()
        
        return node_scatter, edge_lines
    
    def plot_3d_wireframe(self, x_data: Any, y_data: Any, z_data: Any, title: Any = "", **kwargs: Any) -> Any:
        """Create 3D wireframe plot."""
        self.ax.clear()
        
        # Store data for interactions
        self.plot_data = {
            'type': '3d_wireframe',
            'x_data': x_data,
            'y_data': y_data,
            'z_data': z_data,
            'title': title
        }
        
        # Enhanced styling options
        color = kwargs.get('color', 'blue')
        alpha = kwargs.get('alpha', 0.7)
        linewidth = kwargs.get('linewidth', 1)
        
        wireframe = self.ax.plot_wireframe(x_data, y_data, z_data, color=color,
                                         alpha=alpha, linewidth=linewidth)
        
        self._apply_3d_styling(title)
        self.canvas.draw()
        
        return wireframe
    
    def update_3d_data(self, new_data: dict[str, Any]) -> None:
        """Update 3D plot with new data (for real-time updates)."""
        plot_type = new_data.get('type', self.plot_data.get('type', '3d_scatter'))
        
        if plot_type == '3d_scatter':
            self.plot_3d_scatter(
                new_data.get('x_data', []),
                new_data.get('y_data', []),
                new_data.get('z_data', []),
                new_data.get('title', '')
            )
        elif plot_type == '3d_surface':
            self.plot_3d_surface(
                new_data.get('x_data', []),
                new_data.get('y_data', []),
                new_data.get('z_data', []),
                new_data.get('title', '')
            )
        elif plot_type == '3d_graph':
            self.plot_graph_3d(
                new_data.get('nodes', []),
                new_data.get('edges', []),
                new_data.get('title', '')
            )
        
        # Trigger update callback if set
        if self.update_callback:
            self.update_callback(new_data)
    
    def _apply_3d_styling(self, title: str) -> None:
        """Apply consistent 3D styling."""
        self.ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        self.ax.set_xlabel('X', fontsize=12)
        self.ax.set_ylabel('Y', fontsize=12)
        self.ax.set_zlabel('Z', fontsize=12)
        
        # Set background color
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        # Make pane edges more subtle
        self.ax.xaxis.pane.set_edgecolor('gray')
        self.ax.yaxis.pane.set_edgecolor('gray')
        self.ax.zaxis.pane.set_edgecolor('gray')
        self.ax.xaxis.pane.set_alpha(0.1)
        self.ax.yaxis.pane.set_alpha(0.1)
        self.ax.zaxis.pane.set_alpha(0.1)
    
    def _rotate_view(self, axis: str, angle: float) -> None:
        """Rotate the 3D view around specified axis."""
        current_elev = self.ax.elev
        current_azim = self.ax.azim
        
        if axis == 'x':
            self.ax.view_init(elev=current_elev + angle, azim=current_azim)
        elif axis == 'y':
            self.ax.view_init(elev=current_elev, azim=current_azim + angle)
        elif axis == 'z':
            # Z rotation is more complex in matplotlib
            self.ax.view_init(elev=current_elev + angle/2, azim=current_azim + angle/2)
        
        self.canvas.draw()
    
    def _set_view_preset(self, preset: str) -> None:
        """Set predefined view angles."""
        if preset == 'top':
            self.ax.view_init(elev=90, azim=0)
        elif preset == 'side':
            self.ax.view_init(elev=0, azim=0)
        elif preset == 'isometric':
            self.ax.view_init(elev=30, azim=45)
        elif preset == 'front':
            self.ax.view_init(elev=0, azim=90)
        
        self.canvas.draw()
    
    def _toggle_animation(self) -> None:
        """Toggle automatic rotation animation."""
        self.animation_active = not self.animation_active

        if self.animation_active:
            self.animate_btn.configure(text="⏸️ Stop")
            # Reduced-motion users get a static isometric view, not a loop
            if not self.chart._reduced_motion:
                self._start_animation()
        else:
            self.animate_btn.configure(text="🎬 Animate")
            if self._rot_anim_id:
                self.chart.scheduler.cancel(self._rot_anim_id, "user-stop")
                self._rot_anim_id = None

    def _start_animation(self) -> None:
        """Start rotation animation via the engine tween scheduler."""
        if not self.animation_active:
            return

        def step(t: float) -> None:
            self.ax.view_init(elev=30, azim=360 * t)

        def next_revolution() -> None:
            if self.animation_active:
                self._start_animation()

        self._rot_anim_id = self.chart.animate(
            3000, step, easing=LINEAR,
            on_done=next_revolution, chart_name="3d-rotation",
        )
    
    def _reset_view(self) -> None:
        """Reset view to default."""
        self.ax.view_init(elev=30, azim=45)
        self.canvas.draw()
    
    def _export_3d_plot(self) -> None:
        """Export 3D plot to file."""
        from tkinter import filedialog
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("SVG files", "*.svg"),
                ("PDF files", "*.pdf"),
                ("All files", "*.*")
            ]
        )
        
        if filename:
            self.figure.savefig(filename, dpi=300, bbox_inches='tight')
    
    def _on_click(self, event: Any) -> None:
        """Handle mouse click events for 3D selection."""
        if not self.interaction_config['selection_enabled'] or event.inaxes != self.ax:
            return
        
        # 3D selection is more complex - simplified implementation
        if event.button == 1 and self.plot_data.get('type') == '3d_graph':  # Left click
                nodes = self.plot_data.get('nodes', [])
                if nodes:
                    # Find closest node (simplified 2D projection)
                    min_dist = float('inf')
                    selected_node = None
                    
                    for i, node in enumerate(nodes):
                        # Project 3D point to 2D screen coordinates (simplified)
                        x_proj = node[0]
                        y_proj = node[1]
                        
                        dist = ((x_proj - event.xdata)**2 + (y_proj - event.ydata)**2)**0.5
                        if dist < min_dist:
                            min_dist = dist
                            selected_node = {'index': i, 'position': node}
                    
                    if selected_node and self.selection_callback:
                        self.selection_callback(selected_node)
    
    def _on_hover(self, event: Any) -> None:
        """Handle mouse hover events - annotate the nearest graph node."""
        annot = getattr(self, '_hover_annot', None)
        if annot is not None:
            annot.remove()
            self._hover_annot = None

        if event.inaxes != self.ax or event.xdata is None or event.ydata is None:
            return

        nodes = self.plot_data.get('nodes', [])
        if not nodes:
            return

        # Nodes are stored as [x, y, z]; hover matching uses the x/y projection,
        # consistent with the click-selection handler.
        best_idx, best_dist = min(
            enumerate(nodes),
            key=lambda item: (item[1][0] - event.xdata) ** 2
                           + (item[1][1] - event.ydata) ** 2,
        )
        best_dist = best_dist ** 0.5
        if best_dist > 0.15:  # data units - ignore far hovers
            return

        node = nodes[best_idx]
        self._hover_annot = self.ax.annotate(
            f"node {best_idx} ({node[0]:.3g}, {node[1]:.3g}, {node[2]:.3g})",
            xy=(node[0], node[1]),
            xytext=(10, 10),
            textcoords='offset points',
            fontsize=8,
            bbox=dict(boxstyle='round,pad=0.3', facecolor='wheat', alpha=0.9),
            arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'),
        )
        self.canvas.draw_idle()
    
    def clear(self) -> None:
        """Clear the 3D plot."""
        self.ax.clear()
        self.plot_data = {}
        self.selected_elements = []
        self.canvas.draw()


# Keep the original class for backward compatibility
class Visualization3D(Enhanced3DVisualization):
    """Backward compatible 3D visualization."""
    pass
