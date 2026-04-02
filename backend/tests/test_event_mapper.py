"""Unit tests for SSE event mapper functions.

Tests verify D-02 mapping table and D-03 conflict extraction logic.
"""

from app.api.event_mapper import build_conflict_warning, map_astream_event
from tests.fixtures.mock_agent import (
    MOCK_CHECK_CONFLICTS_NO_CONFLICTS,
    MOCK_CHECK_CONFLICTS_WITH_CONFLICTS,
    MOCK_CONTENT_EVENT,
    MOCK_EMPTY_CONTENT_EVENT,
    MOCK_MALFORMED_OUTPUT_EVENT,
    MOCK_TOOL_CALL_EVENT,
    MOCK_TOOL_RESULT_NO_CONFLICT,
    MOCK_UNKNOWN_TYPE_EVENT,
)


class TestMapAstreamEvent:
    """Tests for map_astream_event function."""

    def test_map_tool_call_returns_tool_call_event(self):
        """Tool start event maps to tool_call SSE."""
        result = map_astream_event(MOCK_TOOL_CALL_EVENT)
        assert result is not None
        assert '"type":"tool_call"' in result
        assert '"name":"search_drug_by_name"' in result
        assert '"id":"call_123"' in result

    def test_map_tool_result_returns_tool_result_event(self):
        """Tool result event maps to tool_result SSE."""
        result = map_astream_event(MOCK_TOOL_RESULT_NO_CONFLICT)
        assert result is not None
        assert '"type":"tool_result"' in result

    def test_map_content_returns_content_event(self):
        """Message stream maps to content SSE."""
        result = map_astream_event(MOCK_CONTENT_EVENT)
        assert result is not None
        assert '"type":"content"' in result
        assert "这是回复内容" in result

    def test_map_unknown_type_returns_none(self):
        """Unknown event type returns None."""
        result = map_astream_event(MOCK_UNKNOWN_TYPE_EVENT)
        assert result is None

    def test_map_empty_content_returns_none(self):
        """Empty message content returns None."""
        result = map_astream_event(MOCK_EMPTY_CONTENT_EVENT)
        assert result is None


class TestBuildConflictWarning:
    """Tests for build_conflict_warning function."""

    def test_conflict_warning_extraction_with_conflicts(self):
        """check_drug_conflicts with conflicts emits warning."""
        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
        assert result is not None
        assert '"type":"conflict_warning"' in result
        assert '"severity":"CRITICAL"' in result
        assert "人参 + 藜芦" in result
        assert "十八反" in result

    def test_conflict_warning_no_conflicts_returns_none(self):
        """check_drug_conflicts without conflicts returns None."""
        result = build_conflict_warning(MOCK_CHECK_CONFLICTS_NO_CONFLICTS)
        assert result is None

    def test_non_conflict_tool_returns_none(self):
        """Non-check_drug_conflicts tool returns None."""
        result = build_conflict_warning(MOCK_TOOL_RESULT_NO_CONFLICT)
        assert result is None

    def test_malformed_output_returns_none(self):
        """Malformed JSON in tool output returns None."""
        result = build_conflict_warning(MOCK_MALFORMED_OUTPUT_EVENT)
        assert result is None
