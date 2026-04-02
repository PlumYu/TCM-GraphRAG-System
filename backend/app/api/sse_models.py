"""Pydantic models for SSE event payloads.

Provides structured models for Swagger UI documentation of SSE events.
Each model corresponds to a SSEEventType from sse_events.py.

Decision: D-05 (Phase 5 CONTEXT.md)
"""

from typing import Literal

from pydantic import BaseModel, Field


class AgentStartEvent(BaseModel):
    """Payload for agent_start SSE event."""

    session_id: str = Field(description="Unique session identifier for this chat")


class ToolCallEvent(BaseModel):
    """Payload for tool_call SSE event."""

    name: str = Field(description="Tool function name being invoked")
    args: dict = Field(description="Arguments passed to the tool")
    id: str = Field(description="Unique identifier for this tool call")


class ToolResultEvent(BaseModel):
    """Payload for tool_result SSE event."""

    name: str = Field(description="Tool function name that completed")
    result: dict = Field(description="Result returned by the tool")
    id: str = Field(description="Unique identifier matching the tool call")


class ContentEvent(BaseModel):
    """Payload for content SSE event (LLM streaming)."""

    text: str = Field(description="Text chunk from LLM response")


class ConflictWarningEvent(BaseModel):
    """Payload for conflict_warning SSE event.

    Emitted when check_drug_conflicts detects incompatible drug pairs.
    Severity levels match ConflictInfo from tools/responses.py.
    """

    severity: Literal["CRITICAL", "WARNING", "INFO"] = Field(
        description="Conflict severity: CRITICAL (禁忌), WARNING (慎用), INFO (注意)"
    )
    pairs: list[str] = Field(
        description="Conflicting drug pairs, e.g., ['人参 + 藜芦']"
    )
    reasons: list[str] = Field(
        description="Reasons for each conflict from knowledge graph"
    )


class DoneEvent(BaseModel):
    """Payload for done SSE event (terminal)."""

    session_id: str = Field(description="Session identifier that completed")
    max_steps_reached: bool = Field(
        default=False, description="True if agent stopped due to max_iterations limit"
    )


class ErrorEvent(BaseModel):
    """Payload for error SSE event (terminal)."""

    message: str = Field(description="Error message describing what failed")
    code: str = Field(
        description="Error code: LLM_FAILED, TOOL_FAILED, DATABASE_ERROR, INTERNAL_ERROR"
    )
