"""
utils/logging.py
Logging utilities for step-by-step processing tracking
"""

import logging
from typing import Any, List, Dict, Callable
from datetime import datetime


class ProcessingLogger:
    """Handles step-by-step processing logging"""

    def __init__(self):
        """Initialize processing logger"""
        self.logs: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)

    def log_step(self, step_name: str, details: Any, status: str = "INFO") -> Dict[str, Any]:
        """
        Log a processing step

        Args:
            step_name: Name of the processing step
            details: Details about the step (can be any type)
            status: Status level (INFO, SUCCESS, WARNING, ERROR)

        Returns:
            The log entry that was created
        """
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]

        log_entry = {
            'timestamp': timestamp,
            'step': step_name,
            'details': details,
            'status': status
        }

        # Add to internal logs
        self.logs.append(log_entry)

        # Also log to standard logger
        log_level = getattr(logging, status.upper(), logging.INFO)
        self.logger.log(log_level, f"[{step_name}] {details}")

        return log_entry

    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all logs"""
        return self.logs.copy()

    def clear_logs(self):
        """Clear all logs"""
        self.logs.clear()

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics of logs"""
        total_logs = len(self.logs)
        status_counts = {}

        for log in self.logs:
            status = log['status']
            status_counts[status] = status_counts.get(status, 0) + 1

        return {
            'total_logs': total_logs,
            'status_counts': status_counts,
            'success_rate': status_counts.get('SUCCESS', 0) / max(total_logs, 1) * 100,
            'error_rate': status_counts.get('ERROR', 0) / max(total_logs, 1) * 100
        }

    def create_callback(self) -> Callable[[str, Any, str], Dict[str, Any]]:
        """
        Create a callback function for other modules to use

        Returns:
            A callback function that logs to this logger
        """
        return self.log_step


def setup_logging(level: str = "INFO", log_file: str = None):
    """
    Setup application logging

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional log file path
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Setup console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(console_handler)

    # Setup file handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Reduce noise from some libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)

    return root_logger


class StreamlitLogger(ProcessingLogger):
    """Extended logger that integrates with Streamlit session state"""

    def __init__(self, session_state=None):
        """
        Initialize Streamlit-aware logger

        Args:
            session_state: Streamlit session state object
        """
        super().__init__()
        self.session_state = session_state

    def log_step(self, step_name: str, details: Any, status: str = "INFO") -> Dict[str, Any]:
        """Log step and update Streamlit session state"""
        log_entry = super().log_step(step_name, details, status)

        # Update session state if available
        if self.session_state is not None:
            if not hasattr(self.session_state, 'processing_logs'):
                self.session_state.processing_logs = []
            self.session_state.processing_logs.append(log_entry)

        return log_entry

    def clear_session_logs(self):
        """Clear logs from session state"""
        if self.session_state is not None and hasattr(self.session_state, 'processing_logs'):
            self.session_state.processing_logs = []
        self.clear_logs()