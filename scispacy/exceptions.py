"""
Custom exceptions for scispaCy.

This module defines a hierarchy of exceptions used throughout scispaCy
to provide better error handling and more informative error messages.
"""


class ScispaCyError(Exception):
    """Base exception for all scispaCy errors."""

    pass


class CacheError(ScispaCyError):
    """Raised when there's an error with file caching operations."""

    pass


class DownloadError(CacheError):
    """Raised when downloading a resource fails."""

    pass


class CacheValidationError(CacheError):
    """Raised when cache validation fails."""

    pass


class LinkingError(ScispaCyError):
    """Raised when entity linking operations fail."""

    pass


class KnowledgeBaseError(LinkingError):
    """Raised when knowledge base operations fail."""

    pass


class CandidateGenerationError(LinkingError):
    """Raised when candidate generation fails."""

    pass


class DataUtilError(ScispaCyError):
    """Raised when data utility operations fail."""

    pass


class FileFormatError(DataUtilError):
    """Raised when file format is invalid or unsupported."""

    pass


class SecurityError(ScispaCyError):
    """Raised when security validation fails."""

    pass


class URLValidationError(SecurityError):
    """Raised when URL validation fails."""

    pass


class PathValidationError(SecurityError):
    """Raised when path validation fails."""

    pass


class ConfigurationError(ScispaCyError):
    """Raised when configuration is invalid."""

    pass


class ResourceNotFoundError(ScispaCyError):
    """Raised when a required resource cannot be found."""

    pass


class TimeoutError(ScispaCyError):
    """Raised when an operation times out."""

    pass
