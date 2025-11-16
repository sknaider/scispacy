"""
Enhanced tests for file_cache module with error handling coverage.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import responses

from scispacy.exceptions import (
    CacheError,
    CacheValidationError,
    DownloadError,
    ResourceNotFoundError,
    TimeoutError as ScispaCyTimeoutError,
)
from scispacy.file_cache import (
    cached_path,
    filename_to_url,
    get_from_cache,
    get_http_session,
    http_get,
    url_to_filename,
)


class TestGetHttpSession(unittest.TestCase):
    """Test HTTP session creation with retry logic."""

    def test_session_creation(self):
        """Test that session is created successfully."""
        session = get_http_session()
        self.assertIsNotNone(session)
        self.assertEqual(session.adapters["http://"].max_retries.total, 3)

    def test_custom_retries(self):
        """Test session with custom retry settings."""
        session = get_http_session(max_retries=5, backoff_factor=1.5)
        self.assertEqual(session.adapters["http://"].max_retries.total, 5)


class TestUrlToFilename(unittest.TestCase):
    """Test URL to filename conversion."""

    def test_url_to_filename_basic(self):
        """Test basic URL to filename conversion."""
        url = "https://example.com/model.tar.gz"
        filename = url_to_filename(url)
        self.assertIsInstance(filename, str)
        self.assertTrue(filename.endswith(".model.tar.gz"))

    def test_url_to_filename_with_etag(self):
        """Test URL to filename conversion with ETag."""
        url = "https://example.com/model.tar.gz"
        etag = "abc123"
        filename = url_to_filename(url, etag)
        self.assertIsInstance(filename, str)
        # Should include hash of ETag
        self.assertTrue(len(filename) > len("model.tar.gz"))

    def test_url_to_filename_sanitization(self):
        """Test that dangerous characters are sanitized."""
        url = "https://example.com/../../../etc/passwd"
        filename = url_to_filename(url)
        # Should not contain path traversal
        self.assertNotIn("..", filename)


class TestFilenameToUrl(unittest.TestCase):
    """Test filename to URL retrieval."""

    def setUp(self):
        """Create temporary cache directory."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temporary directory."""
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_filename_to_url_success(self):
        """Test successful filename to URL retrieval."""
        import json

        # Create cache file and metadata
        cache_file = os.path.join(self.temp_dir, "test_file.txt")
        meta_file = cache_file + ".json"

        Path(cache_file).touch()
        with open(meta_file, "w") as f:
            json.dump({"url": "https://example.com/test.txt", "etag": "abc"}, f)

        url, etag = filename_to_url("test_file.txt", cache_dir=self.temp_dir)
        self.assertEqual(url, "https://example.com/test.txt")
        self.assertEqual(etag, "abc")

    def test_filename_to_url_file_not_found(self):
        """Test error when cache file doesn't exist."""
        with pytest.raises(ResourceNotFoundError):
            filename_to_url("nonexistent.txt", cache_dir=self.temp_dir)

    def test_filename_to_url_metadata_not_found(self):
        """Test error when metadata file doesn't exist."""
        cache_file = os.path.join(self.temp_dir, "test_file.txt")
        Path(cache_file).touch()

        with pytest.raises(ResourceNotFoundError):
            filename_to_url("test_file.txt", cache_dir=self.temp_dir)

    def test_filename_to_url_invalid_metadata(self):
        """Test error with invalid JSON metadata."""
        cache_file = os.path.join(self.temp_dir, "test_file.txt")
        meta_file = cache_file + ".json"

        Path(cache_file).touch()
        with open(meta_file, "w") as f:
            f.write("invalid json{")

        with pytest.raises(CacheValidationError):
            filename_to_url("test_file.txt", cache_dir=self.temp_dir)


class TestHttpGet(unittest.TestCase):
    """Test HTTP GET with error handling."""

    @responses.activate
    def test_http_get_success(self):
        """Test successful download."""
        url = "https://example.com/test.txt"
        content = b"test content"

        responses.add(
            responses.GET,
            url,
            body=content,
            status=200,
            headers={"content-length": str(len(content))},
        )

        with tempfile.NamedTemporaryFile(mode="wb", delete=False) as temp_file:
            temp_path = temp_file.name
            try:
                http_get(url, temp_file, timeout=10)
                temp_file.close()

                with open(temp_path, "rb") as f:
                    downloaded = f.read()
                self.assertEqual(downloaded, content)
            finally:
                os.unlink(temp_path)

    @responses.activate
    def test_http_get_timeout(self):
        """Test timeout error."""
        import requests

        url = "https://example.com/test.txt"
        responses.add(responses.GET, url, body=requests.exceptions.Timeout())

        with tempfile.NamedTemporaryFile(mode="wb") as temp_file:
            with pytest.raises(ScispaCyTimeoutError):
                http_get(url, temp_file, timeout=1)

    @responses.activate
    def test_http_get_http_error(self):
        """Test HTTP error handling."""
        url = "https://example.com/test.txt"
        responses.add(responses.GET, url, status=404)

        with tempfile.NamedTemporaryFile(mode="wb") as temp_file:
            with pytest.raises(DownloadError):
                http_get(url, temp_file, timeout=10)


class TestCachedPath(unittest.TestCase):
    """Test cached_path function."""

    def setUp(self):
        """Create temporary directory."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up."""
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_cached_path_local_file_exists(self):
        """Test with existing local file."""
        local_file = os.path.join(self.temp_dir, "test.txt")
        Path(local_file).touch()

        result = cached_path(local_file)
        self.assertEqual(result, local_file)

    def test_cached_path_local_file_not_exists(self):
        """Test with non-existent local file."""
        local_file = "/nonexistent/path/file.txt"

        with pytest.raises(ResourceNotFoundError):
            cached_path(local_file)

    def test_cached_path_invalid_scheme(self):
        """Test with invalid URL scheme."""
        with pytest.raises(ValueError):
            cached_path("ftp://example.com/file.txt")

    @responses.activate
    def test_cached_path_url_download(self):
        """Test downloading from URL."""
        # Mock the URL validation to allow example.com
        with patch("scispacy.file_cache.validate_url"):
            url = "https://s3-us-west-2.amazonaws.com/test.txt"
            content = b"test content"

            # Mock HEAD request
            responses.add(
                responses.HEAD,
                url,
                status=200,
                headers={"ETag": "abc123"},
            )

            # Mock GET request
            responses.add(
                responses.GET,
                url,
                body=content,
                status=200,
                headers={"content-length": str(len(content))},
            )

            result = cached_path(url, cache_dir=self.temp_dir)
            self.assertTrue(os.path.exists(result))

            # Verify content
            with open(result, "rb") as f:
                downloaded = f.read()
            self.assertEqual(downloaded, content)


class TestGetFromCache(unittest.TestCase):
    """Test get_from_cache function."""

    def setUp(self):
        """Create temporary directory."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up."""
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @responses.activate
    def test_get_from_cache_new_file(self):
        """Test downloading a new file."""
        with patch("scispacy.file_cache.validate_url"):
            url = "https://s3-us-west-2.amazonaws.com/test.txt"
            content = b"test content"

            responses.add(
                responses.HEAD,
                url,
                status=200,
                headers={"ETag": "abc123"},
            )

            responses.add(
                responses.GET,
                url,
                body=content,
                status=200,
                headers={"content-length": str(len(content))},
            )

            result = get_from_cache(url, cache_dir=self.temp_dir)
            self.assertTrue(os.path.exists(result))

    @responses.activate
    def test_get_from_cache_head_failure(self):
        """Test HEAD request failure."""
        with patch("scispacy.file_cache.validate_url"):
            url = "https://s3-us-west-2.amazonaws.com/test.txt"
            responses.add(responses.HEAD, url, status=404)

            with pytest.raises(DownloadError):
                get_from_cache(url, cache_dir=self.temp_dir)

    @responses.activate
    def test_get_from_cache_timeout(self):
        """Test timeout during HEAD request."""
        import requests

        with patch("scispacy.file_cache.validate_url"):
            url = "https://s3-us-west-2.amazonaws.com/test.txt"
            responses.add(responses.HEAD, url, body=requests.exceptions.Timeout())

            with pytest.raises(ScispaCyTimeoutError):
                get_from_cache(url, cache_dir=self.temp_dir, timeout=1)


if __name__ == "__main__":
    unittest.main()
