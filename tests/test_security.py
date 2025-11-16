"""
Tests for security module.
"""

import os
import tempfile
import unittest
from pathlib import Path

import pytest

from scispacy.exceptions import PathValidationError, URLValidationError
from scispacy.security import (
    sanitize_filename,
    validate_file_size,
    validate_path,
    validate_url,
)


class TestURLValidation(unittest.TestCase):
    """Test URL validation functionality."""

    def test_validate_url_allowed_domain(self):
        """Test that allowed domains pass validation."""
        # Should not raise
        validate_url("https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/model.tar.gz")
        validate_url("https://ai2-s2-scispacy.s3-us-west-2.amazonaws.com/model.tar.gz")

    def test_validate_url_disallowed_domain(self):
        """Test that disallowed domains fail validation."""
        with pytest.raises(URLValidationError):
            validate_url("https://evil.com/malware.exe")

    def test_validate_url_http_allowed(self):
        """Test that HTTP is allowed by default."""
        # Should not raise
        validate_url(
            "http://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/model.tar.gz"
        )

    def test_validate_url_require_https(self):
        """Test HTTPS requirement."""
        with pytest.raises(URLValidationError):
            validate_url(
                "http://s3-us-west-2.amazonaws.com/model.tar.gz", require_https=True
            )

    def test_validate_url_invalid_scheme(self):
        """Test that invalid schemes fail."""
        with pytest.raises(URLValidationError):
            validate_url("ftp://example.com/file.txt")

    def test_validate_url_no_hostname(self):
        """Test that URLs without hostname fail."""
        with pytest.raises(URLValidationError):
            validate_url("https:///path/to/file")


class TestPathValidation(unittest.TestCase):
    """Test path validation functionality."""

    def test_validate_path_valid(self):
        """Test that valid paths pass validation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            valid_path = os.path.join(tmpdir, "test.txt")
            Path(valid_path).touch()
            result = validate_path(valid_path, allow_create=False)
            assert isinstance(result, Path)

    def test_validate_path_not_exists_allow_create(self):
        """Test path that doesn't exist but allow_create=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            new_path = os.path.join(tmpdir, "newfile.txt")
            result = validate_path(new_path, allow_create=True)
            assert isinstance(result, Path)

    def test_validate_path_not_exists_disallow_create(self):
        """Test path that doesn't exist and allow_create=False."""
        with pytest.raises(PathValidationError):
            validate_path("/nonexistent/path/file.txt", allow_create=False)

    def test_validate_path_traversal_attempt(self):
        """Test that path traversal attempts fail."""
        with pytest.raises(PathValidationError):
            validate_path("../../../etc/passwd")

    def test_validate_path_within_base_dir(self):
        """Test path validation within base directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            subpath = os.path.join(tmpdir, "subdir", "file.txt")
            os.makedirs(os.path.dirname(subpath), exist_ok=True)
            Path(subpath).touch()
            result = validate_path(subpath, base_dir=tmpdir, allow_create=False)
            assert isinstance(result, Path)

    def test_validate_path_outside_base_dir(self):
        """Test that paths outside base_dir fail."""
        with tempfile.TemporaryDirectory() as tmpdir1:
            with tempfile.TemporaryDirectory() as tmpdir2:
                outside_path = os.path.join(tmpdir2, "file.txt")
                Path(outside_path).touch()
                with pytest.raises(PathValidationError):
                    validate_path(outside_path, base_dir=tmpdir1, allow_create=False)


class TestFilenameS sanitization(unittest.TestCase):
    """Test filename sanitization."""

    def test_sanitize_filename_normal(self):
        """Test normal filename."""
        result = sanitize_filename("model.tar.gz")
        assert result == "model.tar.gz"

    def test_sanitize_filename_with_path(self):
        """Test that path separators are removed."""
        result = sanitize_filename("/path/to/file.txt")
        assert result == "file.txt"

    def test_sanitize_filename_dangerous_chars(self):
        """Test that dangerous characters are replaced."""
        result = sanitize_filename("file name with spaces.txt")
        assert " " not in result or result == "file_name_with_spaces.txt"

    def test_sanitize_filename_hidden_file(self):
        """Test that hidden files are made visible."""
        result = sanitize_filename(".hidden")
        assert not result.startswith(".")

    def test_sanitize_filename_long(self):
        """Test that long filenames are truncated."""
        long_name = "a" * 300 + ".txt"
        result = sanitize_filename(long_name)
        assert len(result) <= 255


class TestFileSizeValidation(unittest.TestCase):
    """Test file size validation."""

    def test_validate_file_size_valid(self):
        """Test that valid file sizes pass."""
        # Should not raise
        validate_file_size(1024)  # 1 KB
        validate_file_size(1024 * 1024)  # 1 MB
        validate_file_size(100 * 1024 * 1024)  # 100 MB

    def test_validate_file_size_too_large(self):
        """Test that files over limit fail."""
        with pytest.raises(PathValidationError):
            validate_file_size(2 * 1024 * 1024 * 1024)  # 2 GB (over 1GB limit)

    def test_validate_file_size_custom_limit(self):
        """Test custom file size limit."""
        with pytest.raises(PathValidationError):
            validate_file_size(1024, max_size=512)


if __name__ == "__main__":
    unittest.main()
