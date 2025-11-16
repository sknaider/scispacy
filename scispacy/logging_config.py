"""
Structured logging configuration for scispaCy.

This module provides enterprise-grade logging capabilities with support
for structured logging, log levels, and integration with monitoring systems.
"""

import logging
import logging.config
import os
import sys
from typing import Optional


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.

    Parameters
    ----------
    name : str
        The name of the logger, typically __name__ of the calling module.

    Returns
    -------
    logging.Logger
        Configured logger instance.
    """
    return logging.getLogger(name)


def configure_logging(
    level: Optional[str] = None, json_format: bool = False
) -> None:
    """
    Configure logging for scispaCy.

    Parameters
    ----------
    level : str, optional
        Logging level. If not provided, uses SCISPACY_LOG_LEVEL environment
        variable or defaults to 'INFO'.
    json_format : bool, optional
        If True, output logs in JSON format for structured logging.
        Defaults to False.
    """
    if level is None:
        level = os.getenv("SCISPACY_LOG_LEVEL", "INFO")

    log_level = getattr(logging, level.upper(), logging.INFO)

    # Format for structured logging
    if json_format:
        import json as json_module
        from datetime import datetime

        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_data = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                    "module": record.module,
                    "function": record.funcName,
                    "line": record.lineno,
                }
                if record.exc_info:
                    log_data["exception"] = self.formatException(record.exc_info)
                if hasattr(record, "extra"):
                    log_data.update(record.extra)
                return json_module.dumps(log_data)

        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s "
            "[%(filename)s:%(lineno)d]"
        )

    # Configure root logger
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Get the root logger and configure it
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove existing handlers to avoid duplicates
    root_logger.handlers = []
    root_logger.addHandler(handler)

    # Set scispacy logger level
    scispacy_logger = logging.getLogger("scispacy")
    scispacy_logger.setLevel(log_level)


# Configure logging on module import with defaults
configure_logging()
