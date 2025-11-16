"""
Centralized configuration for scispaCy enterprise features.

This module provides a central place to configure all enterprise features
including logging, security, caching, and performance tuning.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Set

from scispacy.security import DEFAULT_ALLOWED_DOMAINS


@dataclass
class ScispaCyConfig:
    """
    Central configuration for scispaCy enterprise features.

    Parameters
    ----------
    log_level : str
        Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    json_logging : bool
        Whether to use JSON format for logs.
    cache_dir : str
        Directory for caching downloaded models and data.
    allowed_domains : Set[str]
        Set of allowed domains for downloads.
    require_https : bool
        Whether to require HTTPS for all downloads.
    max_download_size : int
        Maximum file size for downloads in bytes.
    request_timeout : int
        Timeout for HTTP requests in seconds.
    max_retries : int
        Maximum number of retry attempts for failed requests.
    num_threads : int
        Number of threads to use for parallel operations.
    validate_security : bool
        Whether to validate URLs and paths for security.
    """

    # Logging configuration
    log_level: str = field(default_factory=lambda: os.getenv("SCISPACY_LOG_LEVEL", "INFO"))
    json_logging: bool = field(default_factory=lambda: os.getenv("SCISPACY_JSON_LOGGING", "false").lower() == "true")

    # Cache configuration
    cache_dir: str = field(
        default_factory=lambda: os.getenv(
            "SCISPACY_CACHE",
            str(Path.home() / ".scispacy")
        )
    )

    # Security configuration
    allowed_domains: Set[str] = field(default_factory=lambda: DEFAULT_ALLOWED_DOMAINS.copy())
    require_https: bool = field(default_factory=lambda: os.getenv("SCISPACY_REQUIRE_HTTPS", "false").lower() == "true")
    max_download_size: int = field(
        default_factory=lambda: int(os.getenv("SCISPACY_MAX_DOWNLOAD_SIZE", str(1024 * 1024 * 1024)))  # 1GB
    )

    # Network configuration
    request_timeout: int = field(default_factory=lambda: int(os.getenv("SCISPACY_REQUEST_TIMEOUT", "30")))
    max_retries: int = field(default_factory=lambda: int(os.getenv("SCISPACY_MAX_RETRIES", "3")))

    # Performance configuration
    num_threads: int = field(
        default_factory=lambda: int(os.getenv("SCISPACY_NUM_THREADS", str(os.cpu_count() or 4)))
    )

    # Feature flags
    validate_security: bool = field(default_factory=lambda: os.getenv("SCISPACY_VALIDATE_SECURITY", "true").lower() == "true")

    def __post_init__(self):
        """Validate configuration values."""
        # Validate log level
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if self.log_level.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {self.log_level}. Must be one of {valid_levels}")

        # Validate numeric values
        if self.max_download_size <= 0:
            raise ValueError("max_download_size must be positive")
        if self.request_timeout <= 0:
            raise ValueError("request_timeout must be positive")
        if self.max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if self.num_threads <= 0:
            raise ValueError("num_threads must be positive")

    def to_dict(self):
        """Convert configuration to dictionary."""
        return {
            "log_level": self.log_level,
            "json_logging": self.json_logging,
            "cache_dir": self.cache_dir,
            "allowed_domains": list(self.allowed_domains),
            "require_https": self.require_https,
            "max_download_size": self.max_download_size,
            "request_timeout": self.request_timeout,
            "max_retries": self.max_retries,
            "num_threads": self.num_threads,
            "validate_security": self.validate_security,
        }


# Global configuration instance
_config: Optional[ScispaCyConfig] = None


def get_config() -> ScispaCyConfig:
    """
    Get the global scispaCy configuration.

    Returns
    -------
    ScispaCyConfig
        The global configuration instance.
    """
    global _config
    if _config is None:
        _config = ScispaCyConfig()
    return _config


def set_config(config: ScispaCyConfig) -> None:
    """
    Set the global scispaCy configuration.

    Parameters
    ----------
    config : ScispaCyConfig
        The configuration to set as global.
    """
    global _config
    _config = config


def reset_config() -> None:
    """Reset the global configuration to defaults."""
    global _config
    _config = None


def configure(**kwargs) -> ScispaCyConfig:
    """
    Configure scispaCy with custom settings.

    Parameters
    ----------
    **kwargs
        Configuration parameters to override defaults.
        See ScispaCyConfig for available parameters.

    Returns
    -------
    ScispaCyConfig
        The updated configuration.

    Examples
    --------
    >>> from scispacy.config import configure
    >>> config = configure(
    ...     log_level="DEBUG",
    ...     num_threads=8,
    ...     request_timeout=60
    ... )
    """
    current = get_config()
    for key, value in kwargs.items():
        if not hasattr(current, key):
            raise ValueError(f"Unknown configuration parameter: {key}")
        setattr(current, key, value)

    # Re-validate after changes
    current.__post_init__()
    return current
