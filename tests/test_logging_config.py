"""
Tests for logging configuration.
"""

import logging
import unittest

from scispacy.logging_config import configure_logging, get_logger


class TestLoggingConfiguration(unittest.TestCase):
    """Test logging configuration."""

    def test_get_logger(self):
        """Test getting a logger."""
        logger = get_logger(__name__)
        self.assertIsInstance(logger, logging.Logger)
        self.assertEqual(logger.name, __name__)

    def test_configure_logging_default(self):
        """Test default logging configuration."""
        configure_logging()
        root_logger = logging.getLogger()
        self.assertIsNotNone(root_logger)
        self.assertTrue(len(root_logger.handlers) > 0)

    def test_configure_logging_debug_level(self):
        """Test configuring debug level."""
        configure_logging(level="DEBUG")
        root_logger = logging.getLogger()
        self.assertEqual(root_logger.level, logging.DEBUG)

    def test_configure_logging_info_level(self):
        """Test configuring info level."""
        configure_logging(level="INFO")
        root_logger = logging.getLogger()
        self.assertEqual(root_logger.level, logging.INFO)

    def test_configure_logging_warning_level(self):
        """Test configuring warning level."""
        configure_logging(level="WARNING")
        root_logger = logging.getLogger()
        self.assertEqual(root_logger.level, logging.WARNING)

    def test_configure_logging_error_level(self):
        """Test configuring error level."""
        configure_logging(level="ERROR")
        root_logger = logging.getLogger()
        self.assertEqual(root_logger.level, logging.ERROR)

    def test_multiple_logger_instances(self):
        """Test that multiple logger instances work."""
        logger1 = get_logger("module1")
        logger2 = get_logger("module2")
        self.assertNotEqual(logger1.name, logger2.name)
        self.assertEqual(logger1.name, "module1")
        self.assertEqual(logger2.name, "module2")


if __name__ == "__main__":
    unittest.main()
