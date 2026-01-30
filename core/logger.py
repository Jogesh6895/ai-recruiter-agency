"""Logging utilities for AI Recruiter Agency.

This module provides centralized logging configuration with support for:
- Console and file logging
- Timestamped log files
- Configurable log levels
- Named loggers for different modules

Usage:
    from core.logger import setup_logger, get_logger

    # Setup logging (usually done once at application start)
    setup_logger()

    # Get logger for current module
    logger = get_logger(__name__)
    logger.info("Application started")
    logger.error("An error occurred", exc_info=True)
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import settings


def setup_logger(
    log_level: Optional[str] = None,
    log_dir: Optional[str] = None,
    log_to_file: bool = True,
    log_to_console: bool = True,
) -> logging.Logger:
    """Setup and configure application logging.

    This function configures the root logger with both file and console
    handlers. It creates timestamped log files in the specified directory.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR).
                  Defaults to settings.log_level.
        log_dir: Directory for log files. Defaults to settings.paths.logs.
        log_to_file: Whether to log to file. Defaults to True.
        log_to_console: Whether to log to console. Defaults to True.

    Returns:
        Configured root logger instance.

    Example:
        >>> logger = setup_logger()
        >>> logger.info("Application started")
    """
    # Get log level from settings if not provided
    level = log_level or settings.log_level
    log_directory = log_dir or settings.paths.logs

    # Create log directory if it doesn't exist
    Path(log_directory).mkdir(parents=True, exist_ok=True)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Add file handler if enabled
    if log_to_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = Path(log_directory) / f"ai_recruiter_{timestamp}.log"

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Add console handler if enabled
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, level.upper()))
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # Log startup message
    root_logger.info(f"Logging initialized at {level} level")
    if log_to_file:
        root_logger.info(f"Log file: {log_file}")

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a named logger instance.

    This function returns a logger with the specified name. The logger
    inherits configuration from the root logger setup by setup_logger().

    Args:
        name: Logger name, typically __name__ of the calling module.

    Returns:
        Named logger instance.

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Module initialized")
    """
    return logging.getLogger(name)


class LoggerMixin:
    """Mixin class to add logging capability to any class.

    This mixin provides a logger property that returns a logger
    named after the class. Useful for adding logging to agent classes
    or other components.

    Example:
        class MyClass(LoggerMixin):
            def do_something(self):
                self.logger.info("Doing something")
    """

    @property
    def logger(self) -> logging.Logger:
        """Get logger named after the class."""
        return logging.getLogger(self.__class__.__name__)
