"""SSE event types and helper functions for structured streaming.

Provides semantic event types decoupled from LangGraph internals,
allowing frontend to consume typed events without framework coupling.

Decision: D-01 (Phase 5 CONTEXT.md)
"""

from enum import Enum

import orjson


# Custom exception classes for error_code mapping
class LLMError(Exception):
    """LLM API call failure."""

    pass


class ToolError(Exception):
    """Tool execution failure."""

    pass


class DatabaseError(Exception):
    """Database connection or query failure."""

    pass


class SSEEventType(str, Enum):
    """Semantic SSE event types for chat streaming.

    Decouples frontend from LangGraph astream_events native names.
    """

    AGENT_START = "agent_start"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONTENT = "content"
    CONFLICT_WARNING = "conflict_warning"
    DONE = "done"
    ERROR = "error"


def sse_event(event_type: SSEEventType, data: dict) -> str:
    """Format an SSE event string with typed payload.

    Args:
        event_type: Semantic event type from SSEEventType enum
        data: Event payload dictionary

    Returns:
        SSE formatted string: "data: {json_payload}\\n\\n"
    """
    payload = {"type": event_type.value, "data": data}
    return f"data: {orjson.dumps(payload).decode()}\n\n"


def error_code(exception: Exception) -> str:
    """Map exception type to SSE error code.

    Args:
        exception: Raised exception during stream

    Returns:
        Error code string for SSE error event
    """
    # Map common exception types to error codes
    exception_name = type(exception).__name__

    if "LLM" in exception_name or "API" in exception_name:
        return "LLM_FAILED"
    if "Tool" in exception_name:
        return "TOOL_FAILED"
    if "Database" in exception_name or "Connection" in exception_name:
        return "DATABASE_ERROR"

    return "INTERNAL_ERROR"
