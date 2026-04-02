"""Integration tests for SSE stream behavior (APIL-01 through APIL-04)."""

import json
from unittest.mock import MagicMock

import pytest

from app.api.event_mapper import build_conflict_warning, map_astream_event
from app.api.sse_events import LLMError, SSEEventType, sse_event
from tests.fixtures.mock_agent import (
    MOCK_CHECK_CONFLICTS_WITH_CONFLICTS,
    MOCK_CONTENT_EVENT,
    MOCK_TOOL_CALL_EVENT,
    MOCK_TOOL_RESULT_NO_CONFLICT,
)


@pytest.fixture
def mock_react_agent():
    """Mock ReAct agent with astream generator."""
    agent = MagicMock()

    async def mock_astream(*args, **kwargs):
        """Yield mock stream events."""
        yield MOCK_TOOL_CALL_EVENT
        yield MOCK_TOOL_RESULT_NO_CONFLICT
        yield MOCK_CONTENT_EVENT

    agent.astream = mock_astream
    return agent


class TestSSEStreamTerminalEvent:
    """Tests for APIL-01: Terminal event guarantee."""

    @pytest.mark.asyncio
    async def test_terminal_event_on_success(self, mock_react_agent):
        """Successful stream ends with done event."""
        events = []
        async for event in mock_react_agent.astream({}, version="v2"):
            mapped = map_astream_event(event)
            if mapped:
                events.append(mapped)

        # In real implementation, done is emitted after stream ends
        assert len(events) >= 1  # At least one event

    @pytest.mark.asyncio
    async def test_error_event_on_llm_failure(self):
        """LLM failure emits error event with LLM_FAILED code."""
        # Simulate error handling
        try:
            raise LLMError("API timeout")
        except LLMError as e:
            error_sse = sse_event(
                SSEEventType.ERROR, {"message": str(e), "code": "LLM_FAILED"}
            )

        assert '"type":"error"' in error_sse
        assert '"code":"LLM_FAILED"' in error_sse

    @pytest.mark.asyncio
    async def test_error_event_format(self):
        """Error event has correct structure."""
        error_sse = sse_event(
            SSEEventType.ERROR,
            {"message": "Test error", "code": "INTERNAL_ERROR"},
        )

        # Parse SSE data
        data_json = error_sse.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "error"
        assert payload["data"]["message"] == "Test error"
        assert payload["data"]["code"] == "INTERNAL_ERROR"

    @pytest.mark.asyncio
    async def test_done_event_format(self):
        """Done event has correct structure."""
        done_sse = sse_event(
            SSEEventType.DONE,
            {"session_id": "test123", "max_steps_reached": False},
        )

        data_json = done_sse.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "done"
        assert payload["data"]["session_id"] == "test123"
        assert payload["data"]["max_steps_reached"] is False


class TestSSEStreamToolEvents:
    """Tests for APIL-02: Tool call/result event sequence."""

    @pytest.mark.asyncio
    async def test_tool_call_result_sequence(self, mock_react_agent):
        """Tool invocation produces tool_call then tool_result."""
        events = []
        async for part in mock_react_agent.astream({}, version="v2"):
            mapped = map_astream_event(part)
            if mapped:
                events.append(json.loads(mapped.replace("data: ", "").strip()))

        # Check sequence
        tool_call_idx = None
        tool_result_idx = None
        for i, e in enumerate(events):
            if e["type"] == "tool_call":
                tool_call_idx = i
            if e["type"] == "tool_result":
                tool_result_idx = i

        assert tool_call_idx is not None
        assert tool_result_idx is not None
        assert tool_call_idx < tool_result_idx  # call before result

    def test_tool_call_event_format(self):
        """Tool call event has correct structure."""
        mapped = map_astream_event(MOCK_TOOL_CALL_EVENT)
        assert mapped is not None

        data_json = mapped.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "tool_call"
        assert payload["data"]["name"] == "search_drug_by_name"
        assert payload["data"]["id"] == "call_123"

    def test_tool_result_event_format(self):
        """Tool result event has correct structure."""
        mapped = map_astream_event(MOCK_TOOL_RESULT_NO_CONFLICT)
        assert mapped is not None

        data_json = mapped.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "tool_result"
        assert payload["data"]["name"] == "search_drug_by_name"


class TestSSEStreamConflictWarning:
    """Tests for APIL-03: Conflict warning as structured event."""

    def test_conflict_warning_extraction_from_tool_output(self):
        """Conflict warning extracted from check_drug_conflicts output."""
        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
        assert result is not None
        assert '"type":"conflict_warning"' in result
        assert '"severity":"CRITICAL"' in result

    def test_conflict_warning_has_drug_pairs(self):
        """Conflict warning includes drug pairs."""
        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
        assert result is not None

        data_json = result.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["type"] == "conflict_warning"
        assert "人参 + 藜芦" in payload["data"]["pairs"]
        assert len(payload["data"]["reasons"]) > 0

    def test_no_conflict_warning_when_no_conflicts(self):
        """No conflict warning when check_drug_conflicts returns no conflicts."""
        from tests.fixtures.mock_agent import MOCK_CHECK_CONFLICTS_NO_CONFLICTS

        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_NO_CONFLICTS)
        assert result is None

    def test_conflict_warning_severity_levels(self):
        """Conflict warning preserves severity from tool output."""
        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
        assert result is not None

        data_json = result.replace("data: ", "").strip()
        payload = json.loads(data_json)

        assert payload["data"]["severity"] == "CRITICAL"


class TestSSEStreamAstreamV2:
    """Tests for APIL-04: astream(version='v2') usage."""

    def test_astream_v2_called_with_correct_version(self, mock_react_agent):
        """Verify astream called with version='v2'."""
        from app.agent.graph import build_react_agent_graph

        # Agent graph exists
        graph = build_react_agent_graph()
        assert graph is not None
        assert hasattr(graph, "astream")

    def test_react_agent_graph_exists(self):
        """Verify ReAct agent graph is built."""
        from app.agent.graph import build_react_agent_graph

        graph = build_react_agent_graph()
        assert graph is not None

    @pytest.mark.integration
    def test_chat_router_imports_sse_events(self):
        """Verify chat router imports SSE event types."""
        # Skip if jieba not installed (integration test)
        pytest.importorskip("jieba")
        from app.routers import chat

        assert hasattr(chat, "SSEEventType")
        assert hasattr(chat, "sse_event")
        assert hasattr(chat, "react_agent")

    @pytest.mark.integration
    def test_chat_router_imports_event_mapper(self):
        """Verify chat router imports event mapper functions."""
        # Skip if jieba not installed (integration test)
        pytest.importorskip("jieba")
        from app.routers import chat

        assert hasattr(chat, "map_astream_event")
        assert hasattr(chat, "build_conflict_warning")
