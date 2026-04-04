"""TCM-GraphRAG 后端结构化日志配置。"""

import logging
import sys
from typing import Any, Dict

from pythonjsonlogger import jsonlogger


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """自定义 JSON 格式化器，正确处理 extra 字段。"""

    def add_fields(
        self,
        log_record: Dict[str, Any],
        record: logging.LogRecord,
        message_dict: Dict[str, Any],
    ) -> None:
        """向日志记录添加自定义字段。"""
        super().add_fields(log_record, record, message_dict)
        # 重命名标准字段以保持一致性
        log_record["timestamp"] = self.formatTime(record)
        log_record["level"] = record.levelname
        log_record["logger"] = record.name


def setup_logging(log_format: str = "text") -> None:
    """
    配置日志输出格式。

    Args:
        log_format: "text" 用于开发环境（可读格式），
                   "json" 用于生产环境（结构化格式）
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)

    if log_format == "json":
        formatter = CustomJsonFormatter(
            "%(timestamp)s %(level)s %(logger)s %(message)s"
        )
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    handler.setFormatter(formatter)
    root_logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的 Logger 实例。

    Args:
        name: Logger 名称（通常为模块的 __name__）

    Returns:
        已配置的 Logger 实例
    """
    return logging.getLogger(name)
