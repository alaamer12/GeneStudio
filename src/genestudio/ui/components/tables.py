"""Table components for data display."""

from functools import partial
from tkinter import ttk
from typing import Any

import customtkinter as ctk


class DataTable(ctk.CTkFrame):
    """Professional data table with sorting, selection, and row payloads.

    Rows may carry an opaque ``data`` dict retrievable via ``get_row_data``;
    selection and double-click callbacks receive positional row indices.
    """
    
    def __init__(self, parent: Any, columns: list[Any], column_widths: list[int] | None = None,
                 show_scrollbar: bool = True, **kwargs: Any) -> None:
        super().__init__(parent, **kwargs)
        
        self._row_data: dict[str, dict[str, Any]] = {}
        self._selection_callbacks: list[Any] = []
        self._double_click_callbacks: list[Any] = []
        
        # Create treeview
        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            selectmode="extended"
        )
        
        # Configure columns
        for i, col in enumerate(columns):
            self.tree.heading(col, text=col, command=partial(self._sort_by, col))
            width = column_widths[i] if column_widths and i < len(column_widths) else 150
            self.tree.column(col, width=width)
        
        # Scrollbars
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        if show_scrollbar:
            vsb.grid(row=0, column=1, sticky="ns")
            hsb.grid(row=1, column=0, sticky="ew")
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.sort_reverse = False
        
        # Events
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-1>", self._on_tree_double_click)
        
    def add_row(self, values: list[Any], data: dict[str, Any] | None = None) -> Any:
        """Add a row to the table. ``data`` is retrievable via get_row_data."""
        item = self.tree.insert("", "end", values=values)
        if data is not None:
            self._row_data[item] = data
        return item
        
    def clear(self) -> None:
        """Clear all rows."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self._row_data.clear()

    def clear_rows(self) -> None:
        """Alias for clear() used by page controllers."""
        self.clear()

    # -- row payloads -------------------------------------------------------

    def _item_index(self, item: str) -> int:
        children = self.tree.get_children("")
        try:
            return children.index(item)
        except ValueError:
            return -1

    def get_row_data(self, row_index: int) -> dict[str, Any]:
        """Return the data dict attached to the row at ``row_index``."""
        children = self.tree.get_children("")
        if 0 <= row_index < len(children):
            return self._row_data.get(children[row_index], {})
        return {}

    # -- events --------------------------------------------------------------

    def bind_selection_change(self, callback: Any) -> None:
        """Register callback invoked with a list of selected row indices."""
        self._selection_callbacks.append(callback)

    def bind_double_click(self, callback: Any) -> None:
        """Register callback invoked with the double-clicked row index."""
        self._double_click_callbacks.append(callback)

    def _on_tree_select(self, event: Any = None) -> None:
        indices = [self._item_index(i) for i in self.tree.selection()]
        indices = [i for i in indices if i >= 0]
        for cb in self._selection_callbacks:
            cb(indices)

    def _on_tree_double_click(self, event: Any) -> None:
        item = self.tree.identify_row(event.y)
        if not item:
            return
        index = self._item_index(item)
        if index < 0:
            return
        for cb in self._double_click_callbacks:
            cb(index)
            
    def _sort_by(self, col: str) -> None:
        """Sort table by column."""
        data = [(self.tree.set(item, col), item) for item in self.tree.get_children("")]
        data.sort(reverse=self.sort_reverse)
        
        for index, (_val, item) in enumerate(data):
            self.tree.move(item, "", index)
        
        self.sort_reverse = not self.sort_reverse
