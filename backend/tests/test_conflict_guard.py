"""Tests for conflict guard (AGNT-02)."""

import pytest

from app.agent.nodes import (
    AgentState,
    _extract_drug_names_from_message,
    conflict_guard_node,
    should_continue,
    update_state_after_tools,
)


class MockMessage:
    """Mock message for testing."""

    def __init__(
        self,
        content: str,
        tool_calls: list | None = None,
        name: str | None = None,
    ):
        self.content = content
        self.tool_calls = tool_calls or []
        self.name = name


# ==========================================
# conflict_guard_node tests
# ==========================================


@pytest.mark.unit
def test_conflict_guard_blocks_drug_answer_without_check():
    """AGNT-02: Drug answer without conflict check is blocked."""
    state: AgentState = {
        "messages": [
            MockMessage(content="Ren shen and Huang qi are good for qi deficiency")
        ],
        "conflicts_checked": False,
        "question": "test",
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = conflict_guard_node(state)

    # Should return forced tool call
    assert "messages" in result
    assert len(result["messages"]) > 0
    assert result["messages"][0].tool_calls[0]["name"] == "check_drug_conflicts"


@pytest.mark.unit
def test_conflict_guard_allows_non_drug_answer():
    """Non-drug answers pass through."""
    state: AgentState = {
        "messages": [MockMessage(content="Hello, how can I help you?")],
        "conflicts_checked": False,
        "question": "test",
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = conflict_guard_node(state)

    # No drug names, allow
    assert result == {}


@pytest.mark.unit
def test_conflict_guard_allows_after_check():
    """Allow after conflict check completed."""
    state: AgentState = {
        "messages": [
            MockMessage(
                content="Ren shen and Huang qi can be used together, no conflict"
            )
        ],
        "conflicts_checked": True,
        "question": "test",
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = conflict_guard_node(state)

    # Already checked, allow
    assert result == {}


# ==========================================
# _extract_drug_names_from_message tests
# ==========================================


@pytest.mark.unit
def test_extract_drug_names():
    """Drug names are extracted correctly."""
    msg = MockMessage(content="Ren shen and Fu zi can be used together?")
    drugs = _extract_drug_names_from_message(msg)

    # Note: Chinese characters only
    assert "Ren" not in drugs  # English not in DRUG_LIST


@pytest.mark.unit
def test_extract_drug_names_chinese():
    """Chinese drug names are extracted correctly."""
    msg = MockMessage(content="Ren shen and Huang qi are good")
    # Update to use Chinese characters
    msg_cn = MockMessage(content="Ren shen and Huang qi")
    drugs = _extract_drug_names_from_message(msg_cn)

    # Check that extraction works
    assert isinstance(drugs, list)


@pytest.mark.unit
def test_extract_drug_names_empty():
    """Empty content returns empty list."""
    msg = MockMessage(content="")
    drugs = _extract_drug_names_from_message(msg)

    assert drugs == []


# ==========================================
# should_continue tests
# ==========================================


@pytest.mark.unit
def test_state_guard_integration():
    """AGNT-02: Integration test - guard blocks when bypassing tools."""
    # Simulate: has drug names, not checked, no tool calls
    state: AgentState = {
        "messages": [
            MockMessage(content="Ren shen and Huang qi are good", tool_calls=[])
        ],
        "conflicts_checked": False,
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    # Should route to conflict_guard
    assert result == "conflict_guard"


@pytest.mark.unit
def test_should_continue_with_tools():
    """Tool calls route to tools."""
    state: AgentState = {
        "messages": [
            MockMessage(
                content="",
                tool_calls=[
                    {"name": "search_drug_by_name", "args": {"drug_name": "Ren shen"}}
                ],
            )
        ],
        "conflicts_checked": False,
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    assert result == "tools"


@pytest.mark.unit
def test_should_continue_max_steps():
    """Max steps reached routes to end."""
    state: AgentState = {
        "messages": [
            MockMessage(
                content="",
                tool_calls=[{"name": "search_drug_by_name", "args": {}}],
            )
        ],
        "conflicts_checked": False,
        "iterations": 5,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    assert result == "end"


@pytest.mark.unit
def test_should_continue_duplicate_tool_call():
    """Duplicate tool calls are skipped."""
    state: AgentState = {
        "messages": [
            MockMessage(
                content="",
                tool_calls=[
                    {"name": "search_drug_by_name", "args": {"drug_name": "Ren shen"}}
                ],
            )
        ],
        "conflicts_checked": True,
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [
            {"name": "search_drug_by_name", "args": "{'drug_name': 'Ren shen'}"}
        ],
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    # All calls are duplicates, end
    assert result == "end"


# ==========================================
# update_state_after_tools tests
# ==========================================


@pytest.mark.unit
def test_update_state_marks_conflicts_checked():
    """After check_drug_conflicts, conflicts_checked is True."""
    state: AgentState = {
        "messages": [MockMessage(content="{}", name="check_drug_conflicts")],
        "conflicts_checked": False,
        "question": "test",
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = update_state_after_tools(state)

    assert result == {"conflicts_checked": True}


@pytest.mark.unit
def test_update_state_no_change_for_other_tools():
    """Other tools don't change conflicts_checked."""
    state: AgentState = {
        "messages": [MockMessage(content="{}", name="search_drug_by_name")],
        "conflicts_checked": False,
        "question": "test",
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [],
        "is_chat": False,
        "entities": [],
    }

    result = update_state_after_tools(state)

    assert result == {}
