"""API 模块：SSE 流式事件处理。"""

from app.api.sse_events import (
    DatabaseError,
    LLMError,
    SSEEventType,
    ToolError,
    error_code,
    sse_event,
)
from app.api.sse_models import (
    AgentStartEvent,
    ConflictWarningEvent,
    ContentEvent,
    DoneEvent,
    ErrorEvent,
    ToolCallEvent,
    ToolResultEvent,
)

__all__ = [
    # 事件类型和辅助函数
    "SSEEventType",
    "sse_event",
    "error_code",
    # Exceptions
    "LLMError",
    "ToolError",
    "DatabaseError",
    # Swagger 文档的 Pydantic 模型
    "AgentStartEvent",
    "ToolCallEvent",
    "ToolResultEvent",
    "ContentEvent",
    "ConflictWarningEvent",
    "DoneEvent",
    "ErrorEvent",
]
