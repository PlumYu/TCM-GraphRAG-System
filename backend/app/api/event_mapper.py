"""Event mapping functions for LangGraph StreamPart to SSE events.

Converts LangGraph astream_events(v2) native events to semantic SSE events,
decoupling frontend from framework internals.

Decision: D-02, D-03 (Phase 5 CONTEXT.md)
"""

import json

from pydantic import ValidationError

from app.api.sse_events import SSEEventType, sse_event
from app.tools.responses import ConflictCheckResponse


def map_astream_event(part: dict) -> str | None:
    """Map LangGraph StreamPart to SSE event string.

    Args:
        part: StreamPart dict with 'type' and 'data' fields

    Returns:
        SSE formatted string or None if event should be skipped
    """
    if part.get("type") == "tasks":
        data = part.get("data", {})
        # TaskPayload (start): has 'id' but no 'error'
        if "id" in data and "error" not in data:
            return sse_event(
                SSEEventType.TOOL_CALL,
                {
                    "name": data.get("name", ""),
                    "args": data.get("input", {}),
                    "id": data["id"],
                },
            )
        # TaskResultPayload (result): has 'error' field (may be None)
        else:
            return sse_event(
                SSEEventType.TOOL_RESULT,
                {
                    "name": data.get("name", ""),
                    "result": data.get("result", {}),
                    "id": data.get("id", ""),
                },
            )
    elif part.get("type") == "messages":
        data = part.get("data")
        if data is not None:
            # stream_mode="messages" yields (message_chunk, metadata) tuple
            if isinstance(data, (list, tuple)) and len(data) >= 2:
                message, metadata = data[0], data[1]
                # Only emit content from the agent node (skip triage, conflict_guard, etc.)
                node_name = (
                    metadata.get("langgraph_node", "")
                    if isinstance(metadata, dict)
                    else ""
                )
                if node_name != "agent":
                    return None
            else:
                message = data
            content = getattr(message, "content", "")
            if content and isinstance(content, str):
                return sse_event(SSEEventType.CONTENT, {"text": content})
    return None


def build_conflict_warning(part: dict) -> str | None:
    """Extract conflict data from check_drug_conflicts tool output.

    Called after tool_result event for check_drug_conflicts.

    Args:
        part: StreamPart dict with tool result data

    Returns:
        SSE conflict_warning event or None if no conflicts
    """
    data = part.get("data", {})
    name = data.get("name", "")

    if name != "check_drug_conflicts":
        return None

    result = data.get("result", {})
    # Tool output is JSON string, parse it
    output_str = result.get("output", "") or result.get("content", "")
    if isinstance(output_str, str) and output_str:
        try:
            parsed = json.loads(output_str)
            response = ConflictCheckResponse(**parsed)
            if response.has_conflicts:
                pairs = [f"{c.drugs[0]} + {c.drugs[1]}" for c in response.conflicts]
                reasons = [c.reason for c in response.conflicts]
                # Get max severity (CRITICAL > WARNING > INFO)
                severity_order = {"CRITICAL": 3, "WARNING": 2, "INFO": 1}
                max_severity = max(
                    response.conflicts,
                    key=lambda c: severity_order.get(c.severity, 0),
                ).severity
                return sse_event(
                    SSEEventType.CONFLICT_WARNING,
                    {
                        "severity": max_severity,
                        "pairs": pairs,
                        "reasons": reasons,
                    },
                )
        except (json.JSONDecodeError, ValidationError):
            pass
    return None
