"""
Logging configuration for python_magnetgmsh.

Provides centralized logging setup with consistent formatting and
configurable output levels.
"""

from __future__ import annotations

import logging
import sys


def setup_logging(
    level: int = logging.INFO,
    log_file: str | None = None,
    verbose: bool = False,
    debug: bool = False
) -> logging.Logger:
    """Configure logging for python_magnetgmsh.

    Parameters
    ----------
    level : int, optional
        Base logging level, by default ``logging.INFO``.
    log_file : str, optional
        Path to a file to additionally log to. If ``None``, no file
        handler is attached.
    verbose : bool, optional
        If True, set level to ``INFO``.
    debug : bool, optional
        If True, set level to ``DEBUG`` and use a more detailed format
        that includes function name and line number.

    Returns
    -------
    logging.Logger
        The configured ``python_magnetgmsh`` root logger.

    Examples
    --------
    >>> from python_magnetgmsh.logging_config import setup_logging
    >>> logger = setup_logging(verbose=True)
    >>> logger.info("Processing started")
    """
    # Determine logging level
    if debug:
        level = logging.DEBUG
    elif verbose:
        level = logging.INFO
    
    # Create logger
    logger = logging.getLogger('python_magnetgmsh')
    logger.setLevel(level)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatters
    if debug:
        # Detailed format for debug mode
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        # Simple format for normal operation
        formatter = logging.Formatter(
            '%(levelname)s: %(message)s'
        )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file, mode='a')
        file_handler.setLevel(logging.DEBUG)  # Always DEBUG for files
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for a specific module.

    Parameters
    ----------
    name : str
        Module name, typically the caller's ``__name__``.

    Returns
    -------
    logging.Logger
        Logger namespaced under ``python_magnetgmsh.<name>``.

    Examples
    --------
    >>> from python_magnetgmsh.logging_config import get_logger
    >>> logger = get_logger(__name__)
    >>> logger.info("Processing geometry")
    """
    return logging.getLogger(f'python_magnetgmsh.{name}')
