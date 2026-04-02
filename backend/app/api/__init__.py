"""API module for SSE streaming and event handling."""

from app.api.event_mapper import build_conflict_warning, map_astream_event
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
    # Event types and helpers
    "SSEEventType",
    "sse_event",
    "error_code",
    # Exceptions
    "LLMError",
    "ToolError",
    "DatabaseError",
    # Event mapping
    "map_astream_event",
    "build_conflict_warning",
    # Pydantic models for Swagger docs
    "AgentStartEvent",
    "ToolCallEvent",
    "ToolResultEvent",
    "ContentEvent",
    "ConflictWarningEvent",
    "DoneEvent",
    "ErrorEvent",
]
