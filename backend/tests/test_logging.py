"""Tests for structured logging configuration."""



def test_logging_module_exists():
    """Verify logging module can be imported."""
    from app.core.logging import get_logger, setup_logging

    assert setup_logging is not None
    assert get_logger is not None


def test_setup_logging_text_mode():
    """Verify setup_logging accepts text mode."""
    import logging

    from app.core.logging import setup_logging

    setup_logging("text")
    logger = logging.getLogger("test")
    assert logger is not None


def test_setup_logging_json_mode():
    """Verify setup_logging accepts json mode."""
    import logging

    from app.core.logging import setup_logging

    setup_logging("json")
    logger = logging.getLogger("test")
    assert logger is not None


def test_get_logger_returns_logger():
    """Verify get_logger returns Logger instance."""
    import logging

    from app.core.logging import get_logger

    logger = get_logger("test_module")
    assert isinstance(logger, logging.Logger)
