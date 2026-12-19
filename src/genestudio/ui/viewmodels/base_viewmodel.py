"""Base ViewModel class with observer pattern and state management."""

from collections.abc import Callable
from contextlib import suppress
from typing import Any

from genestudio.platform.logger import get_logger


class BaseViewModel:
    """Abstract base class for all ViewModels with observer pattern."""
    
    def __init__(self) -> None:
        """Initialize base ViewModel."""
        self.logger = get_logger(self.__class__.__name__)
        self._observers: list[Callable[..., Any]] = []
        self._state: dict[str, Any] = {}
        self._loading_states: dict[str, bool] = {}
        
        # Initialize default state
        self._initialize_state()
    
    def _initialize_state(self) -> None:
        """Initialize default state. Override in subclasses."""
        self._state = {
            'initialized': True,
            'error': None,
            'loading': False
        }
    
    def add_observer(self, callback: Callable[[str, Any], None]) -> None:
        """Add an observer callback for state changes."""
        if callback not in self._observers:
            self._observers.append(callback)
    
    def remove_observer(self, callback: Callable[[str, Any], None]) -> None:
        """Remove an observer callback."""
        if callback in self._observers:
            self._observers.remove(callback)
    
    def notify_observers(self, key: str | None = None, value: Any = None) -> None:
        """Notify all observers of state changes."""
        for callback in self._observers:
            try:
                callback(key, value)
            except Exception as e:
                self.logger.error(f"Error notifying observer: {e}")
    
    def update_state(self, key: str, value: Any, notify: bool = True) -> None:
        """Update state and optionally notify observers."""
        old_value = self._state.get(key)
        self._state[key] = value
        
        if notify and old_value != value:
            self.notify_observers(key, value)
    
    def get_state(self, key: str, default: Any = None) -> Any:
        """Get state value by key."""
        return self._state.get(key, default)
    
    def get_all_state(self) -> dict[str, Any]:
        """Get all state data."""
        return self._state.copy()

    @property
    def state(self) -> dict[str, Any]:
        """Read access to the live state dict (prefer get_state/update_state)."""
        return self._state
    
    def clear_state(self) -> None:
        """Clear all state data."""
        self._state.clear()
        self._initialize_state()
        self.notify_observers()
    
    def set_loading(self, operation: str, loading: bool = True) -> None:
        """Set loading state for a specific operation."""
        self._loading_states[operation] = loading
        self.update_state('loading', any(self._loading_states.values()))
        self.update_state(f'loading_{operation}', loading)
    
    def is_loading(self, operation: str | None = None) -> bool:
        """Check if currently loading (specific operation or any)."""
        if operation:
            return self._loading_states.get(operation, False)
        return any(self._loading_states.values())
    
    def set_error(self, error: str | None, operation: str | None = None) -> None:
        """Set error state."""
        self.update_state('error', error)
        if operation:
            self.update_state(f'error_{operation}', error)
    
    def clear_error(self, operation: str | None = None) -> None:
        """Clear error state."""
        self.set_error(None, operation)
    
    def has_error(self, operation: str | None = None) -> bool:
        """Check if there's an error."""
        if operation:
            return bool(self.get_state(f'error_{operation}'))
        return bool(self.get_state('error'))
    
    def execute_async_operation(self, operation_name: str, operation_func: Callable[..., Any],
                               on_success: Callable[..., Any] | None = None,
                               on_error: Callable[..., Any] | None = None) -> None:
        """Execute an async operation with loading and error handling."""
        from genestudio.platform.async_executor import AsyncExecutor
        
        # Set loading state
        self.set_loading(operation_name, True)
        self.clear_error(operation_name)
        
        def success_handler(result: Any) -> None:
            # Schedule UI updates on main thread
            self._schedule_ui_update(lambda: self._handle_success(operation_name, result, on_success))
        
        def error_handler(error: Any) -> None:
            # Schedule UI updates on main thread
            self._schedule_ui_update(lambda: self._handle_error(operation_name, error, on_error))
        
        AsyncExecutor.run_async(operation_func, success_handler, error_handler)
    
    def _handle_success(self, operation_name: str, result: Any, on_success: Callable[..., Any] | None) -> None:
        """Handle successful operation completion on main thread."""
        self.set_loading(operation_name, False)
        if on_success:
            on_success(result)
    
    def _handle_error(self, operation_name: str, error: Exception, on_error: Callable[..., Any] | None) -> None:
        """Handle operation error on main thread."""
        self.set_loading(operation_name, False)
        error_message = str(error)
        self.set_error(error_message, operation_name)
        self.logger.error(f"Error in {operation_name}: {error_message}")
        if on_error:
            on_error(error)
    
    def _schedule_ui_update(self, callback: Callable[..., Any]) -> None:
        """Schedule a callback to run on the main UI thread."""
        try:
            # Try to find the main window and use its after method
            import tkinter as tk
            
            # Get the default root window
            root = getattr(tk, "_default_root", None)
            if root:
                root.after(0, callback)
            else:
                # Fallback to direct call if no root window
                callback()
        except Exception as e:
            self.logger.warning(f"Failed to schedule UI update, calling directly: {e}")
            # Fallback to direct call
            callback()
    
    def validate_input(self, data: dict[str, Any], rules: dict[str, Callable[..., Any]]) -> tuple[bool, dict[str, str]]:
        """Validate input data against rules."""
        errors = {}
        
        for field, validator in rules.items():
            if field in data:
                try:
                    is_valid, error_message = validator(data[field])
                    if not is_valid:
                        errors[field] = error_message
                except Exception as e:
                    errors[field] = f"Validation error: {e}"
        
        return len(errors) == 0, errors
    
    def log_action(self, action: str, details: dict[str, Any] | None = None) -> None:
        """Log user action for debugging and analytics."""
        log_message = f"User action: {action}"
        if details:
            log_message += f" - {details}"
        self.logger.info(log_message)
    
    def cleanup(self) -> None:
        """Cleanup resources when ViewModel is destroyed."""
        self._observers.clear()
        self._state.clear()
        self._loading_states.clear()
        self.logger.debug("ViewModel cleaned up")
    
    def __del__(self) -> None:
        """Destructor to ensure cleanup."""
        with suppress(Exception):  # Ignore errors during cleanup
            self.cleanup()