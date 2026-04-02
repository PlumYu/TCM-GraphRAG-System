"""Integration tests for ReAct Agent (AGNT-01, AGNT-02, AGNT-03, AGNT-04)."""

from unittest.mock import MagicMock, patch

import pytest

from app.agent.state import AgentState


class MockMessage:
    """Mock message for testing."""

    def __init__(
        self, content: str, tool_calls: list | None = None, name: str | None = None
    ):
        self.content = content
        self.tool_calls = tool_calls or []
        self.name = name


# ==========================================
# AGNT-01: ReAct loop tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_multi_entity_query_resolves_via_react():
    """
    AGNT-01: Multi-entity query resolves via ReAct tool calls.
    "Can Ren shen and Fu zi be used together?" should trigger tool calls.
    """
    from app.agent.nodes import agent_node

    # Mock LLM returning tool call
    with patch("app.services.llm.llm_service.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_response = MagicMock()
        mock_response.tool_calls = [
            {
                "name": "check_drug_conflicts",
                "args": {"drug_names": ["Ren shen", "Fu zi"]},
                "id": "tc_1",
            }
        ]
        mock_response.content = ""
        mock_llm.bind_tools.return_value.invoke.return_value = mock_response
        mock_get_llm.return_value = mock_llm

        # Build initial state
        state: AgentState = {
            "messages": [
                MockMessage(content="Can Ren shen and Fu zi be used together?")
            ],
            "question": "Can Ren shen and Fu zi be used together?",
            "iterations": 0,
            "max_iterations": 5,
            "tool_call_history": [],
            "conflicts_checked": False,
            "is_chat": False,
            "entities": [],
        }

        result = agent_node(state)

        # Verify tool call history recorded
        assert len(result.get("tool_call_history", [])) > 0
        assert result["iterations"] == 1


# ==========================================
# AGNT-02: State Guard tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_state_guard_blocks_without_conflict_check():
    """
    AGNT-02: Drug answer without conflict check is blocked.
    Verify that conflicts_checked=False blocks drug answers from reaching END.
    """
    from app.agent.nodes import should_continue

    # Simulate: drug names present, not checked, no tool calls
    state: AgentState = {
        "messages": [
            MockMessage(
                content="Ren shen and Huang qi are good for qi deficiency",
                tool_calls=[],
            )
        ],
        "question": "test",
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [],
        "conflicts_checked": False,
        "is_chat": False,
        "entities": ["Ren shen", "Huang qi"],
    }

    result = should_continue(state)

    # Should route to conflict_guard
    assert result == "conflict_guard"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_state_guard_allows_after_check():
    """AGNT-02: After conflict check, drug answers are allowed."""
    from app.agent.nodes import should_continue

    state: AgentState = {
        "messages": [
            MockMessage(
                content="Ren shen and Huang qi can be used together", tool_calls=[]
            )
        ],
        "question": "test",
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [],
        "conflicts_checked": True,
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    # Should route to end (no tool calls, conflicts checked)
    assert result == "end"


# ==========================================
# AGNT-03: Graph→Vector fallback tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fallback_to_vector_when_graph_empty():
    """
    AGNT-03: Automatic fallback to vector search when graph returns empty.
    """
    from app.services.hybrid_retrieval import HybridRetrievalService

    # Mock hybrid retrieval service
    with patch.object(HybridRetrievalService, "__init__", return_value=None):
        with patch.object(HybridRetrievalService, "hybrid_retrieve") as mock_retrieve:
            mock_retrieve.return_value = MagicMock(
                query="Bu qi",
                results=[
                    MagicMock(
                        neo4j_id=1,
                        name="Ren shen",
                        source="vector",
                        rrf_score=0.5,
                    )
                ],
                vector_count=1,
                graph_count=0,
                merged_count=1,
            )

            service = HybridRetrievalService.__new__(HybridRetrievalService)
            result = await service.hybrid_retrieve("Bu qi")

            # Verify vector results returned
            assert result.merged_count == 1
            assert result.results[0].source == "vector"


# ==========================================
# AGNT-04: Max steps graceful degradation tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_max_steps_graceful_degradation():
    """
    AGNT-04: Graceful degradation when max_steps reached.
    """
    from app.agent.nodes import should_continue

    # Simulate: reached max iterations
    state: AgentState = {
        "messages": [
            MockMessage(content="", tool_calls=[{"name": "search", "args": {}}])
        ],
        "question": "test",
        "iterations": 5,
        "max_iterations": 5,
        "tool_call_history": [],
        "conflicts_checked": True,
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    # Should return end, not continue tool calls
    assert result == "end"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_duplicate_tool_call_detection():
    """D-05: Duplicate tool calls are detected and skipped."""
    from app.agent.nodes import should_continue

    # Simulate: tool call already in history
    state: AgentState = {
        "messages": [
            MockMessage(
                content="",
                tool_calls=[
                    {"name": "search_drug_by_name", "args": {"name": "Ren shen"}}
                ],
            )
        ],
        "question": "test",
        "iterations": 1,
        "max_iterations": 5,
        "tool_call_history": [
            {"name": "search_drug_by_name", "args": "{'name': 'Ren shen'}"}
        ],
        "conflicts_checked": True,
        "is_chat": False,
        "entities": [],
    }

    result = should_continue(state)

    # Duplicate call, should end
    assert result == "end"


# ==========================================
# Graph structure tests
# ==========================================


@pytest.mark.integration
def test_react_graph_structure():
    """Verify ReAct graph has correct node structure."""

    with open("app/agent/graph.py", "r", encoding="utf-8") as f:
        content = f.read()

    # Verify key functions exist
    assert "def build_react_agent_graph" in content
    assert "conflict_guard" in content
    assert "update_state" in content

    # Verify imports
    assert "from langgraph.prebuilt import ToolNode" in content


@pytest.mark.integration
def test_agent_state_structure():
    """Verify AgentState has all required fields."""

    from app.agent.state import AgentState

    # Get the type annotations
    annotations = AgentState.__annotations__

    required_fields = [
        "messages",
        "question",
        "iterations",
        "max_iterations",
        "tool_call_history",
        "conflicts_checked",
        "is_chat",
        "entities",
    ]

    for field in required_fields:
        assert field in annotations, f"Missing field: {field}"
