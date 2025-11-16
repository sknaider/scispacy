"""
Tests for custom exceptions.
"""

import unittest

from scispacy.exceptions import (
    CacheError,
    CacheValidationError,
    CandidateGenerationError,
    ConfigurationError,
    DataUtilError,
    DownloadError,
    FileFormatError,
    KnowledgeBaseError,
    LinkingError,
    PathValidationError,
    ResourceNotFoundError,
    ScispaCyError,
    SecurityError,
    TimeoutError,
    URLValidationError,
)


class TestExceptionHierarchy(unittest.TestCase):
    """Test exception hierarchy."""

    def test_base_exception(self):
        """Test that ScispaCyError is the base."""
        with self.assertRaises(ScispaCyError):
            raise ScispaCyError("Test error")

    def test_cache_error_hierarchy(self):
        """Test CacheError hierarchy."""
        # CacheError should be a ScispaCyError
        with self.assertRaises(ScispaCyError):
            raise CacheError("Cache error")

        # DownloadError should be a CacheError
        with self.assertRaises(CacheError):
            raise DownloadError("Download failed")

        # CacheValidationError should be a CacheError
        with self.assertRaises(CacheError):
            raise CacheValidationError("Validation failed")

    def test_linking_error_hierarchy(self):
        """Test LinkingError hierarchy."""
        # LinkingError should be a ScispaCyError
        with self.assertRaises(ScispaCyError):
            raise LinkingError("Linking error")

        # KnowledgeBaseError should be a LinkingError
        with self.assertRaises(LinkingError):
            raise KnowledgeBaseError("KB error")

        # CandidateGenerationError should be a LinkingError
        with self.assertRaises(LinkingError):
            raise CandidateGenerationError("Candidate generation failed")

    def test_data_util_error_hierarchy(self):
        """Test DataUtilError hierarchy."""
        # DataUtilError should be a ScispaCyError
        with self.assertRaises(ScispaCyError):
            raise DataUtilError("Data error")

        # FileFormatError should be a DataUtilError
        with self.assertRaises(DataUtilError):
            raise FileFormatError("Invalid format")

    def test_security_error_hierarchy(self):
        """Test SecurityError hierarchy."""
        # SecurityError should be a ScispaCyError
        with self.assertRaises(ScispaCyError):
            raise SecurityError("Security error")

        # URLValidationError should be a SecurityError
        with self.assertRaises(SecurityError):
            raise URLValidationError("Invalid URL")

        # PathValidationError should be a SecurityError
        with self.assertRaises(SecurityError):
            raise PathValidationError("Invalid path")

    def test_exception_messages(self):
        """Test that exceptions carry messages."""
        error_message = "This is a test error message"
        try:
            raise ScispaCyError(error_message)
        except ScispaCyError as e:
            self.assertEqual(str(e), error_message)

    def test_all_exceptions_are_scispacy_errors(self):
        """Test that all custom exceptions inherit from ScispaCyError."""
        exceptions = [
            CacheError,
            DownloadError,
            CacheValidationError,
            LinkingError,
            KnowledgeBaseError,
            CandidateGenerationError,
            DataUtilError,
            FileFormatError,
            SecurityError,
            URLValidationError,
            PathValidationError,
            ConfigurationError,
            ResourceNotFoundError,
            TimeoutError,
        ]

        for exc_class in exceptions:
            with self.assertRaises(ScispaCyError):
                raise exc_class("Test")


class TestSpecificExceptions(unittest.TestCase):
    """Test specific exception types."""

    def test_configuration_error(self):
        """Test ConfigurationError."""
        with self.assertRaises(ConfigurationError):
            raise ConfigurationError("Invalid configuration")

    def test_resource_not_found_error(self):
        """Test ResourceNotFoundError."""
        with self.assertRaises(ResourceNotFoundError):
            raise ResourceNotFoundError("Resource not found")

    def test_timeout_error(self):
        """Test TimeoutError."""
        with self.assertRaises(TimeoutError):
            raise TimeoutError("Operation timed out")


if __name__ == "__main__":
    unittest.main()
