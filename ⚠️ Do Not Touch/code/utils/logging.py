"""
Enhanced session-based logging system.

Provides structured logging with session-specific log files, proper formatting,
and integration with the session management system.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_session_logging(session_name: str, session_logs_dir: str, 
                         log_level: str = "INFO") -> logging.Logger:
    """
    Set up session-specific logging configuration.
    
    Args:
        session_name: Name of the current session
        session_logs_dir: Directory for session log files
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        
    Returns:
        Configured logger instance
    """
    # Create logs directory
    logs_path = Path(session_logs_dir)
    logs_path.mkdir(parents=True, exist_ok=True)
    
    # Create session log file
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = logs_path / f"session_{timestamp}.log"
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_formatter = logging.Formatter(
        fmt='%(levelname)s: %(message)s'
    )
    
    # File handler for detailed logging (NO CONSOLE LOGGING)
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)  # Always debug level for files
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Log session start
    logger.info(f"Session '{session_name}' logging initialized")
    logger.info(f"Log file: {log_file}")
    
    return logger


def setup_api_client_logging(module_name: str) -> logging.Logger:
    """
    Set up logging for API client with appropriate filtering.
    
    Args:
        module_name: Name of the module requesting logger
        
    Returns:
        Configured logger for API client
    """
    logger = logging.getLogger(module_name)
    
    # API client should be less verbose in console
    logger.setLevel(logging.WARNING)
    
    return logger


def log_phase_start(logger: logging.Logger, phase_name: str, description: str) -> None:
    """Log the start of a processing phase."""
    separator = "=" * 60
    logger.info(separator)
    logger.info(f"PHASE START: {phase_name}")
    logger.info(f"Description: {description}")
    logger.info(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(separator)


def log_phase_end(logger: logging.Logger, phase_name: str, 
                 duration_seconds: Optional[float] = None) -> None:
    """Log the completion of a processing phase."""
    separator = "=" * 60
    logger.info(separator)
    logger.info(f"PHASE COMPLETE: {phase_name}")
    if duration_seconds is not None:
        minutes = duration_seconds / 60
        logger.info(f"Duration: {duration_seconds:.2f}s ({minutes:.2f} minutes)")
    logger.info(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(separator)


def log_progress_milestone(logger: logging.Logger, operation: str, 
                          current: int, total: int, 
                          additional_info: Optional[str] = None) -> None:
    """Log progress milestones for long-running operations."""
    percentage = (current / max(total, 1)) * 100
    message = f"{operation}: {current:,}/{total:,} ({percentage:.1f}%)"
    
    if additional_info:
        message += f" - {additional_info}"
        
    logger.info(message)


def log_error_with_context(logger: logging.Logger, error: Exception,
                          context: str, additional_data: Optional[dict] = None) -> None:
    """Log errors with contextual information."""
    logger.error(f"ERROR in {context}: {str(error)}")
    logger.error(f"Error type: {type(error).__name__}")
    
    if additional_data:
        for key, value in additional_data.items():
            logger.error(f"  {key}: {value}")


def create_operation_logger(session_name: str, operation_type: str,
                           session_logs_dir: str) -> logging.Logger:
    """
    Create a specific logger for individual operations.
    
    Args:
        session_name: Name of the current session
        operation_type: Type of operation (e.g., 'archive', 'analysis')
        session_logs_dir: Directory for session log files
        
    Returns:
        Operation-specific logger
    """
    logger_name = f"{session_name}.{operation_type}"
    logger = logging.getLogger(logger_name)
    
    # Create operation-specific log file
    logs_path = Path(session_logs_dir)
    logs_path.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = logs_path / f"{operation_type}_{timestamp}.log"
    
    # Configure handler if not already configured
    if not logger.handlers:
        formatter = logging.Formatter(
            fmt='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        handler = logging.FileHandler(log_file, encoding='utf-8')
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(formatter)
        
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)
        
        logger.info(f"Operation logger initialized for {operation_type}")
    
    return logger

