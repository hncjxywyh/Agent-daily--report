"""Tests for logger module"""
import os
import tempfile
import logging
import pytest
from src.utils.logger import get_logger, setup_logging


def test_get_logger_returns_logger_instance():
    """Test that get_logger returns a Logger instance"""
    logger = get_logger(__name__)
    assert isinstance(logger, logging.Logger)


def test_get_logger_same_name_returns_same_instance():
    """Test that get_logger returns the same instance for the same name"""
    logger1 = get_logger("test_module")
    logger2 = get_logger("test_module")
    assert logger1 is logger2


def test_setup_logging_with_level():
    """Test that setup_logging sets the log level"""
    setup_logging(level="DEBUG")
    root_logger = logging.getLogger()
    assert root_logger.level == logging.DEBUG


def test_setup_logging_with_file():
    """Test that setup_logging creates a file handler"""
    import logging
    tmpdir = tempfile.mkdtemp()
    log_file = os.path.join(tmpdir, "test.log")
    try:
        setup_logging(level="INFO", log_file=log_file)

        logger = get_logger("test_file")
        logger.info("Test message")

        # Close all handlers to release file locks (Windows fix)
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)

        assert os.path.exists(log_file)
        with open(log_file, 'r') as f:
            content = f.read()
        assert "Test message" in content
    finally:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)


def test_setup_logging_default_level():
    """Test that default logging level is INFO"""
    setup_logging()
    root_logger = logging.getLogger()
    assert root_logger.level == logging.INFO


def test_logger_logs_to_stdout():
    """Test that logger outputs to stdout (console handler)"""
    setup_logging(level="INFO")
    logger = get_logger("test_stdout")
    # Should not raise
    logger.info("Test stdout message")
    logger.error("Test error message")
