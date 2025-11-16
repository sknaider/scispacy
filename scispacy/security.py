"""
Security utilities for scispaCy.

This module provides security validation for URLs, paths, and other
potentially dangerous operations.
"""

import os
import re
from pathlib import Path
from typing import List, Optional, Set
from urllib.parse import urlparse

from scispacy.exceptions import PathValidationError, URLValidationError
from scispacy.logging_config import get_logger

logger = get_logger(__name__)

# Default allowed domains for downloads
DEFAULT_ALLOWED_DOMAINS: Set[str] = {
    "s3-us-west-2.amazonaws.com",
    "ai2-s2-scispacy.s3-us-west-2.amazonaws.com",
    "github.com",
    "raw.githubusercontent.com",
}

# Maximum file size for downloads (1GB)
MAX_DOWNLOAD_SIZE = 1024 * 1024 * 1024

# Maximum path depth to prevent path traversal
MAX_PATH_DEPTH = 10


def validate_url(
    url: str, allowed_domains: Optional[Set[str]] = None, require_https: bool = False
) -> None:
    """
    Validate a URL for security concerns.

    Parameters
    ----------
    url : str
        The URL to validate.
    allowed_domains : Set[str], optional
        Set of allowed domain names. If None, uses DEFAULT_ALLOWED_DOMAINS.
    require_https : bool, optional
        If True, only HTTPS URLs are allowed. Defaults to False.

    Raises
    ------
    URLValidationError
        If the URL fails validation.
    """
    if allowed_domains is None:
        allowed_domains = DEFAULT_ALLOWED_DOMAINS

    try:
        parsed = urlparse(url)
    except Exception as e:
        logger.error(f"Failed to parse URL: {url}", extra={"error": str(e)})
        raise URLValidationError(f"Invalid URL format: {url}") from e

    # Check scheme
    if parsed.scheme not in ("http", "https"):
        raise URLValidationError(
            f"URL scheme must be http or https, got: {parsed.scheme}"
        )

    if require_https and parsed.scheme != "https":
        raise URLValidationError("HTTPS required but got HTTP URL")

    # Check domain
    hostname = parsed.hostname
    if not hostname:
        raise URLValidationError("URL must have a hostname")

    # Check if domain is in allowed list
    domain_allowed = False
    for allowed_domain in allowed_domains:
        if hostname == allowed_domain or hostname.endswith(f".{allowed_domain}"):
            domain_allowed = True
            break

    if not domain_allowed:
        logger.warning(
            f"URL domain not in allowlist: {hostname}",
            extra={"url": url, "hostname": hostname},
        )
        raise URLValidationError(
            f"Domain '{hostname}' not in allowed domains. "
            f"Allowed: {', '.join(sorted(allowed_domains))}"
        )

    logger.debug(f"URL validation passed: {url}")


def validate_path(
    path: str, base_dir: Optional[str] = None, allow_create: bool = True
) -> Path:
    """
    Validate a file path for security concerns.

    Parameters
    ----------
    path : str
        The path to validate.
    base_dir : str, optional
        Base directory that the path must be within. If None, no restriction.
    allow_create : bool, optional
        If True, the path doesn't need to exist. Defaults to True.

    Returns
    -------
    Path
        Validated Path object.

    Raises
    ------
    PathValidationError
        If the path fails validation.
    """
    try:
        path_obj = Path(path).resolve()
    except Exception as e:
        logger.error(f"Failed to resolve path: {path}", extra={"error": str(e)})
        raise PathValidationError(f"Invalid path: {path}") from e

    # Check for path traversal attempts
    path_parts = path_obj.parts
    if len(path_parts) > MAX_PATH_DEPTH:
        raise PathValidationError(
            f"Path depth exceeds maximum ({MAX_PATH_DEPTH}): {path}"
        )

    # Check if path contains suspicious patterns
    suspicious_patterns = ["..", "~"]
    for part in path_parts:
        if part in suspicious_patterns:
            raise PathValidationError(f"Path contains suspicious pattern: {path}")

    # If base_dir is specified, ensure path is within it
    if base_dir:
        base_path = Path(base_dir).resolve()
        try:
            path_obj.relative_to(base_path)
        except ValueError:
            raise PathValidationError(
                f"Path '{path}' is not within base directory '{base_dir}'"
            )

    # Check if path exists (if required)
    if not allow_create and not path_obj.exists():
        raise PathValidationError(f"Path does not exist: {path}")

    logger.debug(f"Path validation passed: {path}")
    return path_obj


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize a filename to prevent security issues.

    Parameters
    ----------
    filename : str
        The filename to sanitize.
    max_length : int, optional
        Maximum allowed filename length. Defaults to 255.

    Returns
    -------
    str
        Sanitized filename.
    """
    # Remove any path separators
    filename = os.path.basename(filename)

    # Remove or replace dangerous characters
    # Allow alphanumeric, dots, hyphens, underscores
    filename = re.sub(r"[^\w\.-]", "_", filename)

    # Prevent hidden files
    if filename.startswith("."):
        filename = "_" + filename[1:]

    # Truncate to max length
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        if len(ext) > max_length // 2:
            ext = ext[: max_length // 2]
        filename = name[: max_length - len(ext)] + ext

    return filename


def validate_file_size(size: int, max_size: int = MAX_DOWNLOAD_SIZE) -> None:
    """
    Validate that a file size is within acceptable limits.

    Parameters
    ----------
    size : int
        File size in bytes.
    max_size : int, optional
        Maximum allowed size in bytes. Defaults to MAX_DOWNLOAD_SIZE.

    Raises
    ------
    PathValidationError
        If the file size exceeds the maximum.
    """
    if size > max_size:
        raise PathValidationError(
            f"File size ({size} bytes) exceeds maximum ({max_size} bytes)"
        )

    logger.debug(f"File size validation passed: {size} bytes")
