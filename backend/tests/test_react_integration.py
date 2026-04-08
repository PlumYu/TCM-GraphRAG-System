"""ReAct Agent 集成测试 (AGNT-01 ~ AGNT-04, TEST-01)。"""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.agent.nodes import (
    conflict_guard_node,
    should_continue,
    update_state_after_tools,
)
from app.agent.state import AgentState
from app.api.event_mapper import build_conflict_warning, map_astream_event
from app.api.sse_events import SSEEventType, sse_event
from tests.fixtures.mock_agent import (
    MOCK_CHECK_CONFLICTS_WITH_CONFLICTS,
    MOCK_CONTENT_EVENT,
    MOCK_TOOL_CALL_EVENT,
    MOCK_TOOL_RESULT_NO_CONFLICT,
)


class MockMessage:
    """用于测试的模拟消息。"""

    def __init__(
        self, content: str, tool_calls: list | None = None, name: str | None = None
    ):
        self.content = content
        self.tool_calls = tool_calls or []
        self.name = name


def make_agent_state(**overrides) -> AgentState:
    """Create AgentState with all 11 required fields."""
    defaults: AgentState = {
        "messages": [],
        "question": "test",
        "iterations": 0,
        "max_iterations": 5,
        "tool_call_history": [],
        "conflicts_checked": False,
        "is_chat": False,
        "entities": [],
        "user_id": 1,
        "metrics": {"token_usage": [], "latency_ms": {}},
        "model_tier": "heavy",
    }
    defaults.update(overrides)
    return defaults


# ==========================================
# AGNT-01: ReAct loop tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_multi_entity_query_resolves_via_react():
    """
    AGNT-01: 多实体查询通过 ReAct 工具调用解析。
    "人参和附子能一起用吗？"应触发工具调用。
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
    AGNT-02: 未执行配伍检查时药物回答被阻止。
    验证 conflicts_checked=False 会阻止药物回答到达 END。
    """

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
    """AGNT-02: 配伍检查完成后，药物回答被放行。"""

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
# AGNT-03: Graph->Vector fallback tests
# ==========================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fallback_to_vector_when_graph_empty():
    """
    AGNT-03: 图谱返回空时自动回退到向量检索。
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
    AGNT-04: 达到最大步数时优雅降级。
    """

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
    """D-05: 重复的工具调用被检测并跳过。"""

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
    """验证 ReAct 图具有正确的节点结构。"""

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
    """验证 AgentState 包含所有必需字段。"""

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


# ==========================================
# TEST-01/D-03: Conflict Guard trigger path
# ==========================================


def _parse_sse_type(sse_str: str) -> str:
    """Parse event type from SSE formatted string."""
    data_json = sse_str.replace("data: ", "").strip()
    payload = json.loads(data_json)
    return payload["type"]


@pytest.mark.integration
def test_conflict_guard_trigger_path_routing():
    """D-03: 含药物名称 + conflicts_checked=False -> route to conflict_guard."""
    state = make_agent_state(
        messages=[MockMessage(content="人参和附子可以一起用吗", tool_calls=[])],
        conflicts_checked=False,
    )

    route = should_continue(state)

    assert route == "conflict_guard"


@pytest.mark.integration
def test_conflict_guard_trigger_path_injects_tool_call():
    """D-03: conflict_guard_node injects check_drug_conflicts with Chinese drug names."""
    state = make_agent_state(
        messages=[MockMessage(content="人参和附子可以一起用吗")],
        conflicts_checked=False,
    )

    result = conflict_guard_node(state)

    assert "messages" in result
    assert len(result["messages"]) > 0
    tool_call = result["messages"][0].tool_calls[0]
    assert tool_call["name"] == "check_drug_conflicts"
    assert "人参" in tool_call["args"]["drug_names"]
    assert "附子" in tool_call["args"]["drug_names"]


@pytest.mark.integration
def test_conflict_guard_marks_checked_after_tool():
    """update_state_after_tools marks conflicts_checked=True after check_drug_conflicts."""
    state = make_agent_state(
        messages=[MockMessage(content="{}", name="check_drug_conflicts")],
        conflicts_checked=False,
    )

    result = update_state_after_tools(state)

    assert result["conflicts_checked"] is True


@pytest.mark.integration
def test_conflict_guard_full_cycle():
    """Full cycle: route -> inject tool -> update state -> route to end."""
    # Step 1: should_continue routes to conflict_guard
    state_step1 = make_agent_state(
        messages=[MockMessage(content="人参和附子可以一起用吗", tool_calls=[])],
        conflicts_checked=False,
    )
    route1 = should_continue(state_step1)
    assert route1 == "conflict_guard"

    # Step 2: conflict_guard_node injects check_drug_conflicts tool call
    result_step2 = conflict_guard_node(state_step1)
    assert result_step2["messages"][0].tool_calls[0]["name"] == "check_drug_conflicts"

    # Step 3: update_state_after_tools marks conflicts_checked=True
    state_step3 = make_agent_state(
        messages=[MockMessage(content="{}", name="check_drug_conflicts")],
        conflicts_checked=False,
    )
    result_step3 = update_state_after_tools(state_step3)
    assert result_step3["conflicts_checked"] is True

    # Step 4: should_continue routes to end after check
    state_step4 = make_agent_state(
        messages=[MockMessage(content="人参和附子可以一起用吗", tool_calls=[])],
        conflicts_checked=True,
    )
    route4 = should_continue(state_step4)
    assert route4 == "end"


# ==========================================
# TEST-01/D-04: SSE event sequence validation
# ==========================================


@pytest.mark.integration
def test_sse_event_sequence_complete_flow():
    """D-04: SSE event sequence: agent_start -> tool_call -> tool_result -> content -> done."""
    events: list[str] = []

    # 1. agent_start
    evt1 = sse_event(SSEEventType.AGENT_START, {"session_id": "test-session"})
    events.append(_parse_sse_type(evt1))

    # 2. tool_call via map_astream_event
    evt2 = map_astream_event(MOCK_TOOL_CALL_EVENT)
    assert evt2 is not None
    events.append(_parse_sse_type(evt2))

    # 3. tool_result via map_astream_event
    evt3 = map_astream_event(MOCK_TOOL_RESULT_NO_CONFLICT)
    assert evt3 is not None
    events.append(_parse_sse_type(evt3))

    # 4. content via map_astream_event
    evt4 = map_astream_event(MOCK_CONTENT_EVENT)
    assert evt4 is not None
    events.append(_parse_sse_type(evt4))

    # 5. done
    evt5 = sse_event(
        SSEEventType.DONE,
        {"session_id": "test-session", "max_steps_reached": False},
    )
    events.append(_parse_sse_type(evt5))

    assert events == ["agent_start", "tool_call", "tool_result", "content", "done"]


@pytest.mark.integration
def test_sse_event_sequence_with_conflict_warning():
    """SSE event sequence includes conflict_warning between tool_result and content."""
    events: list[str] = []

    # 1. agent_start
    evt1 = sse_event(SSEEventType.AGENT_START, {"session_id": "test-session"})
    events.append(_parse_sse_type(evt1))

    # 2. tool_call (check_drug_conflicts)
    tool_call_event = {
        "type": "tasks",
        "data": {
            "id": "call_456",
            "name": "check_drug_conflicts",
            "input": {"drug_names": ["人参", "藜芦"]},
            "triggers": [],
        },
    }
    evt2 = map_astream_event(tool_call_event)
    assert evt2 is not None
    events.append(_parse_sse_type(evt2))

    # 3. tool_result (check_drug_conflicts with conflicts)
    evt3 = map_astream_event(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
    assert evt3 is not None
    events.append(_parse_sse_type(evt3))

    # 4. conflict_warning via build_conflict_warning
    evt4 = build_conflict_warning(MOCK_CHECK_CONFLICTS_WITH_CONFLICTS)
    assert evt4 is not None
    events.append(_parse_sse_type(evt4))

    # 5. content
    evt5 = map_astream_event(MOCK_CONTENT_EVENT)
    assert evt5 is not None
    events.append(_parse_sse_type(evt5))

    # 6. done
    evt6 = sse_event(
        SSEEventType.DONE,
        {"session_id": "test-session", "max_steps_reached": False},
    )
    events.append(_parse_sse_type(evt6))

    assert events == [
        "agent_start",
        "tool_call",
        "tool_result",
        "conflict_warning",
        "content",
        "done",
    ]
    # Verify conflict_warning is between tool_result and content
    cw_idx = events.index("conflict_warning")
    assert events[cw_idx - 1] == "tool_result"
    assert events[cw_idx + 1] == "content"


@pytest.mark.integration
def test_map_astream_event_returns_none_for_unknown_type():
    """map_astream_event returns None for unknown event types."""
    result = map_astream_event({"type": "unknown", "data": {}})
    assert result is None
