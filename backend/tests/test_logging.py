"""结构化日志配置测试。"""


def test_logging_module_exists():
    """验证日志模块可正常导入。"""
    from app.core.logging import get_logger, setup_logging

    assert setup_logging is not None
    assert get_logger is not None


def test_setup_logging_text_mode():
    """验证 setup_logging 支持文本模式。"""
    import logging

    from app.core.logging import setup_logging

    setup_logging("text")
    logger = logging.getLogger("test")
    assert logger is not None


def test_setup_logging_json_mode():
    """验证 setup_logging 支持 JSON 模式。"""
    import logging

    from app.core.logging import setup_logging

    setup_logging("json")
    logger = logging.getLogger("test")
    assert logger is not None


def test_get_logger_returns_logger():
    """验证 get_logger 返回 Logger 实例。"""
    import logging

    from app.core.logging import get_logger

    logger = get_logger("test_module")
    assert isinstance(logger, logging.Logger)
