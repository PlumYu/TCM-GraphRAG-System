"""SSE 事件类型与辅助函数，用于结构化流式推送。

提供语义化事件类型，与 LangGraph 内部解耦，
前端可消费类型化事件而无需依赖框架细节。

Decision: D-01 (Phase 5 CONTEXT.md)
"""

from enum import Enum

import orjson


# 自定义异常类，用于 error_code 映射
class LLMError(Exception):
    """LLM API 调用失败。"""

    pass


class ToolError(Exception):
    """工具执行失败。"""

    pass


class DatabaseError(Exception):
    """数据库连接或查询失败。"""

    pass


class SSEEventType(str, Enum):
    """聊天流式推送的语义化 SSE 事件类型。

    与 LangGraph astream_events 原生事件名称解耦。
    """

    AGENT_START = "agent_start"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONTENT = "content"
    CONFLICT_WARNING = "conflict_warning"
    SOURCES = "sources"  # Source citations for traceability (STAB-01)
    IMAGE_PROCESSING = "image_processing"  # Image uploaded, VLM processing started
    IMAGE_RESULT = "image_result"  # Herb identification complete (MULT-01)
    TONGUE_RESULT = "tongue_result"  # Tongue diagnosis complete (MULT-03)
    DONE = "done"
    ERROR = "error"


def sse_event(event_type: SSEEventType, data: dict) -> str:
    """将事件格式化为 SSE 字符串。

    Args:
        event_type: SSEEventType 枚举中的语义事件类型
        data: 事件负载字典

    Returns:
        SSE 格式字符串: "data: {json_payload}\\n\\n"
    """
    payload = {"type": event_type.value, "data": data}
    return f"data: {orjson.dumps(payload, default=str).decode()}\n\n"


def error_code(exception: Exception) -> str:
    """将异常类型映射为 SSE 错误码。

    Args:
        exception: 流式推送过程中抛出的异常

    Returns:
        SSE 错误事件的错误码字符串
    """
    # 将常见异常类型映射到错误码
    exception_name = type(exception).__name__

    if "LLM" in exception_name or "API" in exception_name:
        return "LLM_FAILED"
    if "Tool" in exception_name:
        return "TOOL_FAILED"
    if "Database" in exception_name or "Connection" in exception_name:
        return "DATABASE_ERROR"

    return "INTERNAL_ERROR"
