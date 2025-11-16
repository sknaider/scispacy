"""
Tests for configuration module.
"""

import os
import unittest

import pytest

from scispacy.config import (
    ScispaCyConfig,
    configure,
    get_config,
    reset_config,
    set_config,
)


class TestScispaCyConfig(unittest.TestCase):
    """Test ScispaCyConfig dataclass."""

    def setUp(self):
        """Reset config before each test."""
        reset_config()

    def test_default_config(self):
        """Test default configuration values."""
        config = ScispaCyConfig()
        self.assertEqual(config.log_level, "INFO")
        self.assertFalse(config.json_logging)
        self.assertFalse(config.require_https)
        self.assertTrue(config.validate_security)
        self.assertEqual(config.request_timeout, 30)
        self.assertEqual(config.max_retries, 3)

    def test_custom_config(self):
        """Test custom configuration values."""
        config = ScispaCyConfig(
            log_level="DEBUG",
            json_logging=True,
            request_timeout=60,
            max_retries=5,
        )
        self.assertEqual(config.log_level, "DEBUG")
        self.assertTrue(config.json_logging)
        self.assertEqual(config.request_timeout, 60)
        self.assertEqual(config.max_retries, 5)

    def test_invalid_log_level(self):
        """Test that invalid log level raises error."""
        with pytest.raises(ValueError, match="Invalid log level"):
            ScispaCyConfig(log_level="INVALID")

    def test_invalid_max_download_size(self):
        """Test that invalid max download size raises error."""
        with pytest.raises(ValueError, match="max_download_size must be positive"):
            ScispaCyConfig(max_download_size=-1)

    def test_invalid_timeout(self):
        """Test that invalid timeout raises error."""
        with pytest.raises(ValueError, match="request_timeout must be positive"):
            ScispaCyConfig(request_timeout=0)

    def test_invalid_max_retries(self):
        """Test that invalid max_retries raises error."""
        with pytest.raises(ValueError, match="max_retries must be non-negative"):
            ScispaCyConfig(max_retries=-1)

    def test_invalid_num_threads(self):
        """Test that invalid num_threads raises error."""
        with pytest.raises(ValueError, match="num_threads must be positive"):
            ScispaCyConfig(num_threads=0)

    def test_to_dict(self):
        """Test conversion to dictionary."""
        config = ScispaCyConfig(log_level="DEBUG", num_threads=8)
        config_dict = config.to_dict()
        self.assertIsInstance(config_dict, dict)
        self.assertEqual(config_dict["log_level"], "DEBUG")
        self.assertEqual(config_dict["num_threads"], 8)
        self.assertIn("allowed_domains", config_dict)


class TestGlobalConfig(unittest.TestCase):
    """Test global configuration functions."""

    def setUp(self):
        """Reset config before each test."""
        reset_config()

    def test_get_config(self):
        """Test getting global config."""
        config = get_config()
        self.assertIsInstance(config, ScispaCyConfig)

    def test_get_config_singleton(self):
        """Test that get_config returns same instance."""
        config1 = get_config()
        config2 = get_config()
        self.assertIs(config1, config2)

    def test_set_config(self):
        """Test setting global config."""
        new_config = ScispaCyConfig(log_level="ERROR")
        set_config(new_config)
        config = get_config()
        self.assertEqual(config.log_level, "ERROR")

    def test_reset_config(self):
        """Test resetting config."""
        config1 = get_config()
        reset_config()
        config2 = get_config()
        self.assertIsNot(config1, config2)

    def test_configure(self):
        """Test configure function."""
        config = configure(log_level="WARNING", num_threads=16)
        self.assertEqual(config.log_level, "WARNING")
        self.assertEqual(config.num_threads, 16)

    def test_configure_invalid_param(self):
        """Test configure with invalid parameter."""
        with pytest.raises(ValueError, match="Unknown configuration parameter"):
            configure(invalid_param="value")

    def test_configure_invalid_value(self):
        """Test configure with invalid value."""
        with pytest.raises(ValueError, match="Invalid log level"):
            configure(log_level="INVALID")


class TestEnvironmentVariables(unittest.TestCase):
    """Test environment variable configuration."""

    def setUp(self):
        """Clear environment variables and reset config."""
        for key in list(os.environ.keys()):
            if key.startswith("SCISPACY_"):
                del os.environ[key]
        reset_config()

    def tearDown(self):
        """Clear environment variables."""
        for key in list(os.environ.keys()):
            if key.startswith("SCISPACY_"):
                del os.environ[key]

    def test_log_level_from_env(self):
        """Test log level from environment variable."""
        os.environ["SCISPACY_LOG_LEVEL"] = "ERROR"
        reset_config()
        config = get_config()
        self.assertEqual(config.log_level, "ERROR")

    def test_num_threads_from_env(self):
        """Test num_threads from environment variable."""
        os.environ["SCISPACY_NUM_THREADS"] = "12"
        reset_config()
        config = get_config()
        self.assertEqual(config.num_threads, 12)

    def test_request_timeout_from_env(self):
        """Test request_timeout from environment variable."""
        os.environ["SCISPACY_REQUEST_TIMEOUT"] = "45"
        reset_config()
        config = get_config()
        self.assertEqual(config.request_timeout, 45)

    def test_json_logging_from_env(self):
        """Test json_logging from environment variable."""
        os.environ["SCISPACY_JSON_LOGGING"] = "true"
        reset_config()
        config = get_config()
        self.assertTrue(config.json_logging)

    def test_require_https_from_env(self):
        """Test require_https from environment variable."""
        os.environ["SCISPACY_REQUIRE_HTTPS"] = "true"
        reset_config()
        config = get_config()
        self.assertTrue(config.require_https)


if __name__ == "__main__":
    unittest.main()
